"""Explicit encrypted snapshots; never restores over a live data directory."""
import base64
import hashlib
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import time

MAGIC=b'IRIS-BACKUP-1\0'
MAX_BYTES=64*1024*1024
STORES=('memory.sqlite3','tasks.sqlite3','goals.sqlite3','organizer.sqlite3','action_history.sqlite3','jobs.sqlite3','projects.sqlite3',
        'conversation_journal.sqlite3','reminders.sqlite3','monitors.sqlite3')
JOURNAL_KEY='conversation_journal.key'
# What each file holds, for the owner's report.
LABELS={'memory.sqlite3':'Memories and business projects','tasks.sqlite3':'Tasks','goals.sqlite3':'Goals',
        'organizer.sqlite3':'Automatic organisation history','action_history.sqlite3':'Action history (receipts only)',
        'jobs.sqlite3':'Notes jobs and job applications','projects.sqlite3':'Project checkpoints',
        'conversation_journal.sqlite3':'Conversation history','reminders.sqlite3':'Reminders','monitors.sqlite3':'Email watches'}
MAIN_TABLE={'memory.sqlite3':'memory_items','tasks.sqlite3':'tasks','goals.sqlite3':'goals','organizer.sqlite3':'activity',
            'action_history.sqlite3':'action_receipts','jobs.sqlite3':'notes_jobs','projects.sqlite3':'projects',
            'conversation_journal.sqlite3':'exchanges','reminders.sqlite3':'reminders','monitors.sqlite3':'monitors'}
# Newest layout of each file this IRIS understands (its PRAGMA user_version).
SCHEMAS={name:1 if name in ('tasks.sqlite3','goals.sqlite3','projects.sqlite3','conversation_journal.sqlite3','reminders.sqlite3') else 0
         for name in STORES}
RECONNECT=('Restored email watches are off. After setting up email, ask IRIS to watch again.',
           'Interrupted notes jobs stay stopped until you resume them. No text message is sent for an old reminder.',
           'Passwords, API keys, calendar links, email accounts and school sign-ins are never in a backup: run setup.bat again.',
           'Your Obsidian notes and files are not included; copy the vault yourself and choose its folder in setup.bat.')

class BackupError(ValueError):
    pass


def _safe_path(path):
    path = Path(path).absolute()
    for item in (path, *path.parents):
        if item.is_symlink() or (hasattr(item, 'is_junction') and item.is_junction()):
            raise BackupError('Backup paths cannot use symbolic links or junctions.')
    return path


def _projects(db, portable):
    """Rebuild only validated envelopes in RAM, eliminating free-page plaintext.

    Portable JSON exists only inside the authenticated passphrase archive. Restore
    verifies fresh destination-account protection before any database reaches disk.
    """
    from iris.desktop.secrets import protect, unprotect
    from iris.generalist.continuity import ProjectContinuity
    schema = 'CREATE TABLE projects (id TEXT PRIMARY KEY, payload BLOB NOT NULL)'
    try:
        if db.execute('PRAGMA user_version').fetchone()[0] != 1:
            raise ValueError
        objects = db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master').fetchall()
        expected = {('table','projects','projects'), ('index','sqlite_autoindex_projects_1','projects')}
        if len(objects) != 2 or {tuple(row[:3]) for row in objects} != expected:
            raise ValueError
        table_sql = next(row[3] for row in objects if row[0] == 'table')
        if ''.join(table_sql.lower().split()) != ''.join(schema.lower().split()):
            raise ValueError
        rows = db.execute('SELECT id,payload FROM projects LIMIT 11').fetchall()
        if len(rows) > 10:
            raise ValueError
        with closing(sqlite3.connect(':memory:')) as clean:
            clean.execute('PRAGMA temp_store=MEMORY')
            clean.execute(schema)
            clean.execute('PRAGMA user_version=1')
            for identifier, payload in rows:
                value = ProjectContinuity.decode_envelope(identifier, payload, unprotect if portable else lambda b:b)
                raw = json.dumps(value, separators=(',', ':'), allow_nan=False).encode()
                result = raw if portable else protect(raw)
                if ProjectContinuity.decode_envelope(identifier, result, (lambda b:b) if portable else unprotect) != value:
                    raise ValueError
                clean.execute('INSERT INTO projects VALUES (?,?)', (identifier, result))
            clean.commit()
            _integrity(clean)
            return clean.serialize()
    except Exception:
        raise BackupError('Protected project records are unreadable or incompatible. Keep the original store; '
                          'use the original Windows environment or a valid portable backup. Nothing was published.') from None

def _cipher(password,salt):
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    if not isinstance(password,str) or not 12<=len(password)<=1024:
        raise BackupError('Use a recovery passphrase of 12 to 1024 characters.')
    key=Scrypt(salt=salt,length=32,n=2**17,r=8,p=1).derive(password.encode('utf-8'))
    return Fernet(base64.urlsafe_b64encode(key))

def _integrity(db):
    if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:
        raise BackupError('Database integrity verification failed.')

def _schema(db,name,recorded=None):
    version=db.execute('PRAGMA user_version').fetchone()[0]
    if recorded is not None and (type(recorded) is not int or recorded!=version):
        raise BackupError('A stored record does not match its recorded version.')
    if version>SCHEMAS[name]:
        raise BackupError(f'{LABELS[name]} come from a newer IRIS. Update IRIS, then try again. Nothing was published.')

def _tables(db):
    return {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}

def _journal(db,convert):
    """Rebuild the journal in RAM: readable rows for the archive (convert opens them), or sealed again (convert seals)."""
    if 'exchanges' not in _tables(db) or db.execute('PRAGMA user_version').fetchone()[0]!=1:
        raise BackupError('The conversation history is in an unsupported format. Nothing was published.')
    with closing(sqlite3.connect(':memory:')) as clean:
        clean.execute('PRAGMA temp_store=MEMORY')
        clean.execute('CREATE TABLE exchanges (at TEXT NOT NULL, session TEXT NOT NULL, owner TEXT NOT NULL, iris TEXT NOT NULL)')
        clean.execute('CREATE INDEX exchanges_at ON exchanges(at)')
        for at,session,owner,iris in db.execute('SELECT at,session,owner,iris FROM exchanges ORDER BY rowid'):
            clean.execute('INSERT INTO exchanges VALUES (?,?,?,?)',(at,session,convert(owner),convert(iris)))
        clean.execute('PRAGMA user_version=1')
        clean.commit()
        _integrity(clean)
        return clean.serialize()

def _journal_out(source):
    """Opens this Windows account's journal; the archive's own encryption protects it from here."""
    from cryptography.fernet import Fernet,InvalidToken
    from iris.desktop.secrets import unprotect
    try:
        fernet=Fernet(unprotect((source/JOURNAL_KEY).read_bytes()))
    except (OSError,ValueError):
        raise BackupError('The conversation history key is missing or belongs to another Windows account. '
                          'Nothing was published.') from None
    def convert(token):
        try:return fernet.decrypt(token.encode('ascii')).decode('utf-8')
        except (InvalidToken,ValueError):
            raise BackupError('A conversation record is damaged. Nothing was published.') from None
    return convert

def _no_authority(db,name):
    """Restored records are history. Nothing in them may start work, contact anyone or stand as approval."""
    tables=_tables(db)
    if name=='monitors.sqlite3' and 'monitors' in tables:
        db.execute('UPDATE monitors SET active=0')
    elif name=='reminders.sqlite3' and 'reminders' in tables:
        db.execute("UPDATE reminders SET sms_state='suppressed' WHERE sms_state IN ('queued','sending')")
    elif name=='jobs.sqlite3' and 'notes_jobs' in tables:
        if 'status' in {row[1] for row in db.execute('PRAGMA table_info(notes_jobs)')}:
            db.execute("UPDATE notes_jobs SET status='interrupted',stage='interrupted' "
                       "WHERE status IN ('queued','running','cancelling')")
    db.commit()

def _jobs(db,portable):
    from iris.desktop.secrets import protect, unprotect
    if 'notes_jobs' not in _tables(db):return  # only job applications were ever tracked
    transform=unprotect if portable else protect
    # All payload conversion occurs in the in-memory snapshot, never live data.
    for identifier,topic,result in db.execute('SELECT id,topic,result FROM notes_jobs').fetchall():
        db.execute('UPDATE notes_jobs SET topic=?,result=? WHERE id=?',
            (transform(bytes(topic)),transform(bytes(result)) if result is not None else None,identifier))
    db.commit()
    db.execute('VACUUM')  # updating rows leaves the old text in free pages, which would reach the disk

def create(source,destination,password,*,app_stopped=False):
    if not app_stopped:
        raise BackupError('Stop all IRIS processes before taking a multi-store snapshot.')
    source=_safe_path(source).resolve(strict=True);destination=_safe_path(destination)
    if destination.exists():raise BackupError('Backup destination already exists.')
    records={};versions={};total=0
    for name in STORES:
        path=source/name
        _safe_path(path)
        for suffix in ('-wal','-shm','-journal'):_safe_path(str(path)+suffix)
        if not path.exists():continue
        if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_BYTES:
            raise BackupError('Unsupported or oversized source store.')
        deadline=time.monotonic()+15
        def progress(*_):
            if time.monotonic()>deadline:raise BackupError('Snapshot timed out; stop IRIS and try again.')
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as origin, closing(sqlite3.connect(':memory:')) as snapshot:
            origin.backup(snapshot,pages=256,progress=progress)
            snapshot.execute('PRAGMA trusted_schema=OFF')
            snapshot.execute('PRAGMA temp_store=MEMORY')
            _integrity(snapshot)
            _schema(snapshot,name)
            if name=='jobs.sqlite3':_jobs(snapshot,True)
            raw=(_projects(snapshot,True) if name=='projects.sqlite3' else
                 _journal(snapshot,_journal_out(source)) if name=='conversation_journal.sqlite3' else snapshot.serialize())
            versions[name]=snapshot.execute('PRAGMA user_version').fetchone()[0]
        total+=len(raw)
        if total>MAX_BYTES:raise BackupError('Backup exceeds the 64 MiB database limit.')
        records[name]={'data':base64.b64encode(raw).decode('ascii'),'sha256':hashlib.sha256(raw).hexdigest(),
                       'schema':versions[name]}
    if not records:raise BackupError('No supported stores found.')
    salt=os.urandom(16)
    plaintext=json.dumps({'version':2,'created':int(time.time()),'stores':records},separators=(',',':')).encode()
    cipher=_cipher(password,salt);encrypted=cipher.encrypt(plaintext)
    # Verify the exact ciphertext before publishing it. Only ciphertext touches disk.
    if cipher.decrypt(encrypted)!=plaintext:raise BackupError('Backup verification failed.')
    fd,stage=tempfile.mkstemp(prefix='.iris-backup-',dir=destination.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(MAGIC+salt+encrypted);stream.flush();os.fsync(stream.fileno())
        # Atomic no-clobber publication on NTFS; unsupported filesystems fail safely.
        os.link(stage,destination)
    finally:
        Path(stage).unlink(missing_ok=True)
    return tuple(records)

def _open_archive(archive,password):
    """{store: database bytes} from a version 1 or 2 archive, after every check that needs no disk."""
    from cryptography.fernet import InvalidToken
    archive=_safe_path(archive)
    if archive.stat().st_size>MAX_BYTES*3:raise BackupError('Archive is too large.')
    raw=archive.read_bytes()
    if not raw.startswith(MAGIC) or len(raw)<len(MAGIC)+17:raise BackupError('Invalid archive.')
    offset=len(MAGIC)
    try:
        plaintext=_cipher(password,raw[offset:offset+16]).decrypt(raw[offset+16:])
        from iris.generalist.continuity import unique_pairs
        manifest=json.loads(plaintext,object_pairs_hook=unique_pairs)
        version=manifest.get('version') if type(manifest) is dict else None
        if type(version) is int and version>2:
            raise BackupError('This backup was made by a newer IRIS. Update IRIS, then restore it.')
        expected={1:{'version','stores'},2:{'version','created','stores'}}.get(version if type(version) is int else None)
        if expected is None or set(manifest)!=expected:raise BackupError('Unsupported archive manifest.')
        stores=manifest['stores']
        if type(stores) is not dict or not stores or not set(stores)<=set(STORES):raise BackupError('Invalid store list.')
        decoded={}
        for name,value in stores.items():
            if version==1:
                decoded[name]=base64.b64decode(value,validate=True)
                continue
            if type(value) is not dict or set(value)!={'data','sha256','schema'}:raise BackupError('Invalid store record.')
            decoded[name]=base64.b64decode(value['data'],validate=True)
            if hashlib.sha256(decoded[name]).hexdigest()!=value['sha256']:
                raise BackupError('A stored record does not match its checksum.')
            with closing(sqlite3.connect(':memory:')) as db:
                db.deserialize(decoded[name])
                _schema(db,name,value['schema'])
        if sum(map(len,decoded.values()))>MAX_BYTES:raise BackupError('Recovered stores exceed size limit.')
    except BackupError:
        raise
    except (InvalidToken,UnicodeError,TypeError,ValueError,sqlite3.Error):
        raise BackupError('Wrong passphrase or invalid/tampered archive.') from None
    return decoded

def restore(archive,destination,password,*,app_stopped=False):
    if not app_stopped:raise BackupError('Stop IRIS before recovery.')
    destination=_safe_path(destination)
    if destination.exists():raise BackupError('Recovery requires a new destination folder.')
    decoded=_open_archive(archive,password)
    stage=Path(tempfile.mkdtemp(prefix='.iris-restore-',dir=destination.parent))
    try:
        for name,data in decoded.items():
            with closing(sqlite3.connect(':memory:')) as snapshot:
                snapshot.deserialize(data)
                snapshot.execute('PRAGMA trusted_schema=OFF')
                snapshot.execute('PRAGMA temp_store=MEMORY')
                _integrity(snapshot)
                _schema(snapshot,name)
                _no_authority(snapshot,name)
                if name=='jobs.sqlite3':_jobs(snapshot,False)
                if name=='conversation_journal.sqlite3':
                    from cryptography.fernet import Fernet
                    from iris.desktop.secrets import protect
                    key=Fernet.generate_key();seal=Fernet(key)
                    protected=_journal(snapshot,lambda text:seal.encrypt(text.encode('utf-8')).decode('ascii'))
                    (stage/JOURNAL_KEY).write_bytes(protect(key))  # bound to this Windows account
                else:
                    protected=_projects(snapshot,False) if name=='projects.sqlite3' else snapshot.serialize()
                (stage/name).write_bytes(protected)
        if destination.exists():raise BackupError('Recovery destination appeared during staging.')
        os.rename(stage,destination)
    finally:
        if stage.exists():
            if stage.resolve().parent!=destination.parent.resolve() or not stage.name.startswith('.iris-restore-'):
                raise BackupError('Unexpected recovery staging location.')
            shutil.rmtree(stage)
    return tuple(decoded)

def report(folder):
    """What a data folder holds, one plain line per store (counts only)."""
    lines=[]
    for name in STORES:
        path=Path(folder)/name
        if not path.is_file():
            lines.append(f'{LABELS[name]}: none')
            continue
        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            tables=_tables(db)
            count=lambda table:db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] if table in tables else 0
            text=str(count(MAIN_TABLE[name]))
            if name=='jobs.sqlite3':text=f"{count('notes_jobs')} notes jobs, {count('applications')} applications"
        lines.append(f'{LABELS[name]}: {text}')
    return lines

def main(argv=None):
    import argparse
    import getpass
    parser=argparse.ArgumentParser(description='Offline encrypted backup/recovery; stop IRIS first. Never overwrites data.')
    parser.add_argument('operation',choices=('create','restore'))
    parser.add_argument('source',type=Path);parser.add_argument('destination',type=Path)
    parser.add_argument('--confirm-app-stopped',action='store_true')
    args=parser.parse_args(argv)
    if args.operation=='create':
        from iris.desktop.instance import running
        root=Path(__file__).resolve().parents[1]
        if args.source.absolute()==(root/'.local') and running(root):parser.error('IRIS is running. Quit it from its tray icon first.')
    if not args.confirm_app_stopped:parser.error('Stop all IRIS processes and pass --confirm-app-stopped.')
    password=getpass.getpass('Recovery passphrase: ')
    if args.operation=='create' and password!=getpass.getpass('Confirm passphrase: '):parser.error('Passphrases differ.')
    try:
        names=globals()[args.operation](args.source,args.destination,password,app_stopped=True)
    except BackupError as error:
        parser.exit(1,str(error)+'\n')
    except (ValueError,OSError,sqlite3.Error):
        parser.exit(1,'Backup/recovery failed; existing owner stores were not replaced.\n')
    print('\n'.join(report(args.source if args.operation=='create' else args.destination)))
    if args.operation=='restore':print('\nTo reconnect:\n- '+'\n- '.join(RECONNECT))
    print(f'{len(names)} stores verified. Keep the passphrase separately; it cannot be recovered by IRIS.')
    return 0

if __name__=='__main__':raise SystemExit(main())
