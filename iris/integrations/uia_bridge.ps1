# Trusted fixed broker. JSON stdin is data, never PowerShell source. One request a line, one answer a line, until stdin
# closes. Only the loaded libraries and the allowed program paths outlive a request; identities are always read afresh.
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$A=[System.Windows.Automation.AutomationElement]
$T=[System.Windows.Automation.TreeScope]
function ClassicControls {
    if($script:classic){return}
    # Classic (Win32) controls such as Windows 10 Notepad's editor and menus are described by Microsoft's own provider
    # table. Windows PowerShell fails to load it by itself, which leaves the editor as an unnamed pane. The first
    # registration runs into that same failed load (once per process); the second one counts and must succeed.
    $name='UIAutomationClientsideProviders, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35'
    $table=[Reflection.Assembly]::Load($name).GetType('UIAutomationClientsideProviders.UIAutomationClientSideProviders').GetField('ClientSideProviderDescriptionTable').GetValue($null)
    try{[System.Windows.Automation.ClientSettings]::RegisterClientSideProviders($table);$script:classic=$true;return}catch{}
    [System.Windows.Automation.ClientSettings]::RegisterClientSideProviders($table)
    $script:classic=$true
}
function Pattern($e,$type) { $e.GetCurrentPattern($type::Pattern) }
function Elements($e,$property,$value) {
    $condition=New-Object System.Windows.Automation.PropertyCondition($property,$value)
    @($e.FindAll($T::Descendants,$condition))
}
function One($items) {
    $items=@($items)
    if($items.Count -ne 1){throw 'Missing or ambiguous accessibility target.'}
    $items[0]
}
function ProcessIdentity($id) {
    $p=Get-Process -Id $id -ErrorAction Stop
    @{pid=[int]$p.Id;exe=$p.Path;started=$p.StartTime.ToUniversalTime().Ticks.ToString()}
}
function AppPaths($app) {
    if($app -eq 'notepad') {
        if($null -eq $script:notepad){
            $package=Get-AppxPackage -Name Microsoft.WindowsNotepad | Where-Object {$_.PublisherId -eq '8wekyb3d8bbwe'}
            $paths=@("$env:WINDIR\System32\notepad.exe")
            foreach($p in $package){$paths+=Join-Path $p.InstallLocation 'Notepad\Notepad.exe'}
            $script:notepad=$paths
        }
        return $script:notepad
    }
    if($app -eq 'calculator') {
        # Looked up once per helper: the identity is checked before every button, and each lookup takes 0.6 s.
        if($null -eq $script:calculator){
            $package=Get-AppxPackage -Name Microsoft.WindowsCalculator | Where-Object {$_.PublisherId -eq '8wekyb3d8bbwe'}
            $script:calculator=@($package | ForEach-Object {Join-Path $_.InstallLocation 'CalculatorApp.exe'})
        }
        return $script:calculator
    }
    throw 'App not allowed.'
}
# By name first: reading the path of every process took most of the 5 s limit on a slow laptop.
function AppProcesses($app,$paths) {
    $names=@($paths | ForEach-Object {[IO.Path]::GetFileNameWithoutExtension($_)} | Sort-Object -Unique)
    @(Get-Process -Name $names -ErrorAction SilentlyContinue | Where-Object {try {$paths -contains $_.Path} catch {$false}})
}
function FindApp($app,$paths,$processes) {
    if($processes.Count -eq 0){return @()}
    $result=@()
    $windows=$A::RootElement.FindAll($T::Children,[System.Windows.Automation.Condition]::TrueCondition)
    foreach($w in $windows) {
        $wp=$w.Current.ProcessId
        $direct=@($processes | Where-Object {$_.Id -eq $wp})
        $element=$w
        if($direct.Count -eq 0 -and $app -eq 'calculator') {
            try{$frame=ProcessIdentity $wp}catch{continue}
            if($frame.exe -ine "$env:WINDIR\System32\ApplicationFrameHost.exe"){continue}
            $children=@()
            foreach($p in $processes){$children+=Elements $w $A::ProcessIdProperty ([int]$p.Id)}
            if($children.Count -eq 0){continue}
            $element=$children[0]
            $direct=@($processes | Where-Object {$_.Id -eq $element.Current.ProcessId})
        }
        if($direct.Count -ne 1){continue}
        if($app -eq 'notepad' -and $w.Current.IsOffscreen){continue}
        $identity=ProcessIdentity $direct[0].Id
        $identity.hwnd=[int]$w.Current.NativeWindowHandle
        $identity.frame_pid=[int]$wp
        $identity.frame_started=(ProcessIdentity $wp).started
        $identity.app=$app
        $result+=@{identity=$identity;name=$w.Current.Name}
    }
    return $result
}
function Bound($identity) {
    $fresh=ProcessIdentity $identity.pid
    if($fresh.exe -ine $identity.exe -or $fresh.started -ne $identity.started -or
       (@(AppPaths $identity.app) -notcontains $fresh.exe)){throw 'Stale application identity.'}
    $frame=ProcessIdentity $identity.frame_pid
    if($frame.started -ne $identity.frame_started){throw 'Stale frame identity.'}
    $root=$A::FromHandle([IntPtr][int]$identity.hwnd)
    if($root.Current.ProcessId -ne $identity.frame_pid -or $root.Current.IsOffscreen){throw 'Stale window.'}
    return $root
}
function Document($identity,$filename) {
    $root=Bound $identity
    # Require exact unique generated filename as the selected tab (modern) or title (classic).
    $tabs=@(Elements $root $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::TabItem))
    if($tabs.Count -gt 0){
        $selected=@($tabs | Where-Object {
            try{(Pattern $_ ([System.Windows.Automation.SelectionItemPattern])).Current.IsSelected}catch{$false}
        })
        $tab=One $selected
        if($tab.Current.Name -cnotin @($filename,"*$filename","$filename *")){throw 'Selected document tab changed.'}
    } else {
        $title=$root.Current.Name.TrimStart('*')
        if(-not $title.StartsWith("$filename - ",[StringComparison]::Ordinal)) {
            # Windows can hide extensions, so "x.txt" is titled "x - Notepad". Then the process must also have been
            # started for that exact file name, or "x.md" could pass for "x.txt".
            $stem=[IO.Path]::GetFileNameWithoutExtension($filename)
            $line=[string](Get-CimInstance Win32_Process -Filter "ProcessId=$([int]$identity.pid)").CommandLine
            if(-not $title.StartsWith("$stem - ",[StringComparison]::Ordinal) -or
               -not $line.Trim().TrimEnd('"').EndsWith("\$filename",[StringComparison]::OrdinalIgnoreCase)) {
                throw 'Document title does not identify the approved file.'
            }
        }
    }
    $editors=@()
    foreach($kind in @([System.Windows.Automation.ControlType]::Document,[System.Windows.Automation.ControlType]::Edit)) {
        foreach($e in (Elements $root $A::ControlTypeProperty $kind)){
            if($e.Current.ProcessId -ne $identity.pid -or $e.Current.IsOffscreen){continue}
            try{$null=Pattern $e ([System.Windows.Automation.TextPattern]);$editors+=$e}catch{}
        }
    }
    $editor=One $editors
    return @{root=$root;editor=$editor;text=(Pattern $editor ([System.Windows.Automation.TextPattern]))}
}
function Text($pattern){$pattern.DocumentRange.GetText(4096).Replace("`r`n","`n").TrimEnd([char]13)}
function InvokeId($root,$id) {
    $e=One (Elements $root $A::AutomationIdProperty $id)
    (Pattern $e ([System.Windows.Automation.InvokePattern])).Invoke()
}
function ExplorerWindows {
    $shell=New-Object -ComObject Shell.Application
    $rows=@()
    foreach($w in @($shell.Windows())) {
        try {
            if($w.FullName -ine "$env:WINDIR\explorer.exe"){continue}
            $element=$A::FromHandle([IntPtr][long]$w.HWND)
            $identity=ProcessIdentity $element.Current.ProcessId
            if($identity.exe -ine "$env:WINDIR\explorer.exe"){continue}
            $identity.hwnd=[long]$w.HWND
            $rows+=@{identity=$identity;path=$w.Document.Folder.Self.Path}
        } catch {}
    }
    return $rows
}
while($null -ne ($line=[Console]::In.ReadLine())) {
$request=$null;$result=$null
try{
$request=$line | ConvertFrom-Json
if($request.operation -in @('document','select','save')){ClassicControls}
switch($request.operation) {
    'discover' {
        $paths=@(AppPaths $request.app)
        $processes=@(AppProcesses $request.app $paths)
        $result=@{windows=@(FindApp $request.app $paths $processes);running=@($processes | ForEach-Object {[int]$_.Id})}
    }
    'document' {
        $d=Document $request.identity $request.filename
        $result=@{text=(Text $d.text);edit_hwnd=[int]$d.editor.Current.NativeWindowHandle;
            class=$d.editor.Current.ClassName;pid=[int]$d.editor.Current.ProcessId}
    }
    'select' {
        $d=Document $request.identity $request.filename
        if((Text $d.text) -cne $request.before){throw 'Document changed before selection.'}
        $range=$d.text.DocumentRange
        if($request.find -ne '') {
            $range=$range.FindText([string]$request.find,$false,$false)
            if($null -eq $range){throw 'Selection not found.'}
        }
        $range.Select()
        $selection=One ($d.text.GetSelection())
        $result=@{selected=$selection.GetText(4096).Replace("`r`n","`n");
            edit_hwnd=[int]$d.editor.Current.NativeWindowHandle;class=$d.editor.Current.ClassName;pid=[int]$d.editor.Current.ProcessId}
    }
    'save' {
        $d=Document $request.identity $request.filename
        if((Text $d.text) -cne $request.after){throw 'Document changed before save.'}
        $file=One (@(Elements $d.root $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::MenuItem)) | Where-Object {$_.Current.Name -eq 'File'})
        try{(Pattern $file ([System.Windows.Automation.ExpandCollapsePattern])).Expand()}
        catch{(Pattern $file ([System.Windows.Automation.InvokePattern])).Invoke()}
        $root=Bound $request.identity
        $save=One (@(Elements $root $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::MenuItem)) | Where-Object {$_.Current.Name -in @('Save','Save Ctrl+S')})
        $null=Document $request.identity $request.filename
        # No Save As dialog automation and no global shortcuts.
        (Pattern $save ([System.Windows.Automation.InvokePattern])).Invoke()
        $result=@{attempted=$true}
    }
    'calculate' {
        if($request.left -notmatch '^\d{1,6}$' -or $request.right -notmatch '^\d{1,6}$' -or $request.operator -notin @('+','-','*','/')){throw 'Expression rejected.'}
        $ids=@('clearButton')
        $ids+=@($request.left.ToCharArray() | ForEach-Object {'num'+$_+'Button'})
        $op=@{ '+'='plusButton';'-'='minusButton';'*'='multiplyButton';'/'='divideButton'}
        $ids+=$op[$request.operator]
        $ids+=@($request.right.ToCharArray() | ForEach-Object {'num'+$_+'Button'})
        $ids+='equalButton'
        $steps=@()
        foreach($id in $ids){InvokeId (Bound $request.identity) $id;$steps+=$id;Start-Sleep -Milliseconds 40}
        $root=Bound $request.identity
        $display=One (Elements $root $A::AutomationIdProperty 'CalculatorResults')
        $result=@{display=$display.Current.Name;invoked=$steps}
    }
    'explorer' { $result=@{windows=@(ExplorerWindows)} }
    'navigate' {
        $matches=@(ExplorerWindows | Where-Object {$_.identity.hwnd -eq $request.identity.hwnd -and $_.identity.pid -eq $request.identity.pid -and $_.identity.started -eq $request.identity.started -and $_.path -eq $request.before})
        $null=One $matches
        # Python verifies both paths are inside the approved disposable workspace.
        $shell=New-Object -ComObject Shell.Application
        $w=One (@($shell.Windows()) | Where-Object {$_.HWND -eq $request.identity.hwnd -and $_.FullName -ieq "$env:WINDIR\explorer.exe"})
        $w.Navigate2([string]$request.path)
        $result=@{attempted=$true}
    }
    default {throw 'Unregistered accessibility operation.'}
}
}catch{$result=@{error=([string]$_.Exception.Message)}}  # which check refused, for the receipt
if($null -ne $request.id){$result.id=$request.id}
[Console]::Out.WriteLine(($result | ConvertTo-Json -Depth 10 -Compress))
[Console]::Out.Flush()
}
