"""Windows process limits for trusted workers; not filesystem/network isolation."""
import ctypes
from ctypes import wintypes
import os
import queue
import subprocess
import threading
import time


class BasicLimits(ctypes.Structure):
    _fields_=[('process_time',ctypes.c_int64),('job_time',ctypes.c_int64),('flags',wintypes.DWORD),
        ('min_working_set',ctypes.c_size_t),('max_working_set',ctypes.c_size_t),
        ('active_processes',wintypes.DWORD),('affinity',ctypes.c_size_t),
        ('priority',wintypes.DWORD),('scheduling',wintypes.DWORD)]


class IOCounts(ctypes.Structure):
    _fields_=[(name,ctypes.c_uint64) for name in ('read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes')]


class ExtendedLimits(ctypes.Structure):
    _fields_=[('basic',BasicLimits),('io',IOCounts),('process_memory',ctypes.c_size_t),
        ('job_memory',ctypes.c_size_t),('peak_process_memory',ctypes.c_size_t),('peak_job_memory',ctypes.c_size_t)]


class ProcessJob:
    def __init__(self):
        if os.name!='nt':raise OSError('Windows Job Object required; no unsafe fallback.')
        self.kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        k=self.kernel
        k.CreateJobObjectW.argtypes=[ctypes.c_void_p,wintypes.LPCWSTR];k.CreateJobObjectW.restype=wintypes.HANDLE
        k.SetInformationJobObject.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD];k.SetInformationJobObject.restype=wintypes.BOOL
        k.AssignProcessToJobObject.argtypes=[wintypes.HANDLE,wintypes.HANDLE];k.AssignProcessToJobObject.restype=wintypes.BOOL
        k.TerminateJobObject.argtypes=[wintypes.HANDLE,wintypes.UINT];k.TerminateJobObject.restype=wintypes.BOOL
        k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL
        self.handle=k.CreateJobObjectW(None,None)
        if not self.handle:raise OSError('Cannot create process job')
        try:self.limit()
        except OSError:self.close();raise

    def limit(self):
        """Windows counts the 10 CPU seconds from when they are set, so setting them again allows 10 more."""
        limits=ExtendedLimits();limits.basic.flags=0x2000|0x100|0x8|0x4
        limits.basic.job_time=10*10_000_000;limits.basic.active_processes=1
        limits.process_memory=128*1024*1024
        if not self.kernel.SetInformationJobObject(self.handle,9,ctypes.byref(limits),ctypes.sizeof(limits)):
            raise OSError('Cannot enforce process limits')

    def assign(self,process):
        if not self.kernel.AssignProcessToJobObject(self.handle,wintypes.HANDLE(int(process._handle))):
            raise OSError('Cannot bind worker to its job; execution refused')

    def terminate(self):
        if self.handle:self.kernel.TerminateJobObject(self.handle,1)

    def close(self):
        if self.handle:self.kernel.CloseHandle(self.handle);self.handle=None


def run_limited(argv,cwd,env,payload,*,timeout=5,cancelled=lambda:False,output_limit=32768):
    """Internal trusted-worker primitive. No model/user command registration uses argv."""
    if not 0<timeout<=5 or not 1<=output_limit<=32768 or len(payload)>160000:
        raise ValueError('Invalid worker bounds')
    job=ProcessJob();process=None;threads=[];buffers=[bytearray(),bytearray()];overflow=threading.Event()
    try:
        process=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            shell=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        job.assign(process)  # Worker must wait for stdin before performing any work.
        def drain(stream,index):
            while True:
                chunk=stream.read(1024)
                if not chunk:break
                remaining=output_limit-len(buffers[index])
                buffers[index].extend(chunk[:remaining])
                if len(chunk)>remaining:overflow.set()
        def send():
            try:process.stdin.write(payload);process.stdin.close()
            except (BrokenPipeError,OSError,ValueError):pass
        for stream,index in ((process.stdout,0),(process.stderr,1)):
            thread=threading.Thread(target=drain,args=(stream,index),daemon=True);thread.start();threads.append(thread)
        thread=threading.Thread(target=send,daemon=True);thread.start();threads.append(thread)
        deadline=time.monotonic()+timeout;state='exited'
        while process.poll() is None:
            if cancelled():state='cancelled';job.terminate();break
            if overflow.is_set():state='output_limit';job.terminate();break
            if time.monotonic()>=deadline:state='timeout';job.terminate();break
            time.sleep(.01)
        process.wait(timeout=2)
        for thread in threads:thread.join(timeout=1)
        if overflow.is_set():state='output_limit'
        return {'state':state,'exit_code':process.returncode,'stdout':bytes(buffers[0]).decode('utf8',errors='replace'),
            'stderr':bytes(buffers[1]).decode('utf8',errors='replace'), 'output_limit':output_limit,
            'job_limits':{'active_processes':1,'process_memory_bytes':128*1024*1024,'cpu_seconds':10,'kill_on_close':True}}
    finally:
        job.close()
        if process is not None:
            if process.poll() is None:process.kill()
            process.wait(timeout=2)
            for stream in (process.stdin,process.stdout,process.stderr):
                try:stream.close()
                except OSError:pass


class LimitedHelper:
    """One trusted worker that answers one line per request, each request under the limits of run_limited.

    Any failure ends the worker, so a late answer can never be taken for the answer to another request.
    """
    def __init__(self,argv,cwd,env,*,output_limit=32768):
        if not 1<=output_limit<=32768:raise ValueError('Invalid worker bounds')
        self.output_limit=output_limit;self.lines=queue.Queue(maxsize=1);self.process=None;self.reader=None
        self.job=ProcessJob()
        try:
            self.process=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,shell=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.job.assign(self.process)  # As above: the worker waits for stdin before performing any work.
            self.reader=threading.Thread(target=self._read,daemon=True);self.reader.start()
        except BaseException:self.close();raise

    def _read(self):
        while True:
            try:line=self.process.stdout.readline(self.output_limit+1)
            except (OSError,ValueError):line=b''
            self.lines.put(line)
            if not line.endswith(b'\n'):return  # closed, or longer than the limit

    def ask(self,payload,*,timeout=5):
        if not 0<timeout<=5 or len(payload)>160000 or b'\n' in payload:raise ValueError('Invalid worker bounds')
        if self.process.poll() is not None:self.close();return {'state':'exited','stdout':''}
        def send():
            try:self.process.stdin.write(payload+b'\n');self.process.stdin.flush()
            except (BrokenPipeError,OSError,ValueError):pass
        line=b''
        try:
            self.job.limit();threading.Thread(target=send,daemon=True).start()
            line=self.lines.get(timeout=timeout)
            state='answered' if line.endswith(b'\n') else 'output_limit' if len(line)>self.output_limit else 'exited'
        except queue.Empty:state='timeout'
        finally:
            if not line.endswith(b'\n'):self.close()
        return {'state':state,'stdout':line.decode('utf8',errors='replace') if state=='answered' else ''}

    def close(self):
        self.job.terminate();self.job.close()
        if self.process is None:return
        if self.process.poll() is None:self.process.kill()
        self.process.wait(timeout=2)
        while self.reader is not None and self.reader.is_alive():
            try:self.lines.get(timeout=.05)
            except queue.Empty:pass
        for stream in (self.process.stdin,self.process.stdout):
            try:stream.close()
            except OSError:pass
