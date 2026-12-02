"""Host-owned receipt matching. Never deserialize model text into evidence."""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json


def argument_digest(capability, arguments):
    wire = json.dumps({'capability': capability, 'arguments': dict(arguments)},
                      sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(wire.encode()).hexdigest()


@dataclass(frozen=True)
class EvidenceClaim:
    receipt_id: str
    execution_id: str
    capability: str
    argument_digest: str
    correlation_id: str


def assess(claim, rows, *, now=None, max_age=300, historical=False):
    """Exact immutable operation binding plus approved, verified host observation.

    rows must come from ActionHistory, never a proposal or a model response.
    Historical support is explicitly not current-state verification.
    """
    answer = {'supported': False, 'state': 'unknown', 'reason': 'missing_evidence',
              'historical': historical}
    if not isinstance(claim, EvidenceClaim) or not all(isinstance(v, str) and v for v in vars(claim).values()):
        return dict(answer, reason='invalid_claim')
    matches = [r for r in rows if r['id'] == claim.receipt_id]
    if len(matches) != 1:
        return answer
    row = matches[0]
    for field, value in (('execution_id', claim.execution_id), ('tool', claim.capability),
                         ('argument_digest', claim.argument_digest), ('correlation_id', claim.correlation_id)):
        if row.get(field) != value:
            return dict(answer, reason='mismatched_'+field)
    answer['state'] = row['outcome']
    if row['approval'] not in ('approved', 'not_required'):
        return dict(answer, reason='not_authorized')
    if row['outcome'] != 'returned':
        return dict(answer, reason='not_completed')
    if row['verification'] not in ('verified', 'validated_returned_data'):
        return dict(answer, reason='not_verified')
    try:
        started = datetime.fromisoformat(row['started'])
        finished = datetime.fromisoformat(row['finished'])
        current = now or datetime.now(timezone.utc)
        if started.tzinfo is None or finished.tzinfo is None or not started <= finished <= current:
            raise ValueError('Invalid time order')
        if not historical and (current-finished).total_seconds() > max_age:
            return dict(answer, reason='stale')
    except (TypeError, ValueError):
        return dict(answer, reason='invalid_timestamp')
    return dict(answer, supported=True, state='historically_verified' if historical else 'verified',
                reason='matched')


def result_summary(result, history, *, prior_receipts=()):
    """Ground known tool responses in current host records, never generated prose."""
    from iris.tools.models import ResultStatus
    if result.status == ResultStatus.PREVIEW:
        return 'Preview only. No operation was executed.', {'supported': False, 'state': 'preview'}
    if prior_receipts is None:
        return 'Execution records are unavailable. The outcome is unverified; check before retrying.', {'supported': False, 'state': 'unknown'}
    if result.receipt_id in prior_receipts:
        return 'This result belongs to an earlier operation. The current outcome is unverified.', {'supported': False, 'state': 'historical'}
    if result.status == ResultStatus.FAILED:
        code = str(result.failure.code) if result.failure else 'execution_failed'
        denied = code in ('approval_rejected', 'approval_required', 'authority_denied', 'invalid_arguments', 'unknown_tool')
        return (('Operation not executed: ' if denied else 'Operation did not complete; effects may remain: ')
                + code.replace('_', ' ') + '. No automatic retry.',
                {'supported': False, 'state': 'denied' if denied else 'failed', 'reason': code})
    if result.plan is None:
        return 'No matching host execution record is available. The outcome is unverified.', {'supported': False, 'state': 'unknown'}
    claim = EvidenceClaim(result.receipt_id, result.plan.id, result.plan.spec.name,
                          argument_digest(result.plan.spec.name, result.plan.arguments),
                          result.correlation_id or result.plan.id)
    try:
        check = assess(claim, history.rows())
    except Exception:
        check = {'supported': False, 'state': 'unknown', 'reason': 'evidence_unavailable'}
    label = result.plan.spec.name.replace('_', ' ')
    args = dict(result.plan.arguments)
    target = next((args[k] for k in ('path','app','folder') if isinstance(args.get(k),str)),None)
    if target is not None:
        from iris.memory.redaction import contains_secret
        if not contains_secret(target):
            label += ' ['+target[:160].replace('\n',' ').replace('\r',' ')+']'
    if check['supported']:
        return f'{label}: verified for this exact operation. This does not verify unrelated work or later changes.', check
    return f'{label}: returned, but completion is unverified ({check["reason"]}). Check the actual outcome before retrying.', check
