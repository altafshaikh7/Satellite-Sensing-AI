"""Opt-in loopback launch tickets and ephemeral HttpOnly sessions.
Never enabled by configuration alone; the local CLI explicitly enables this mode.
"""
import hashlib
import ipaddress
import secrets
import threading
import time
from fastapi import HTTPException

COOKIE='satquery_local_session'

class LocalSessions:
    def __init__(self,users):
        self.users=set(users);self.enabled=False;self.tickets={};self.sessions={};self.lock=threading.Lock()
    @staticmethod
    def fingerprint(value):return hashlib.sha256(value.encode()).hexdigest()
    def issue(self,user):
        if not self.enabled or user not in self.users:raise ValueError('Local session owner is not configured.')
        with self.lock:
            self._expire()
            if len(self.tickets)>=8:raise ValueError('Too many pending local launches.')
            value=secrets.token_urlsafe(32);self.tickets[self.fingerprint(value)]=(user,time.monotonic()+300)
            return value
    def _expire(self):
        now=time.monotonic()
        for table in (self.tickets,self.sessions):
            for key,(_,until) in list(table.items()):
                if until<=now:table.pop(key,None)
    def boundary(self,request):
        try:loopback=ipaddress.ip_address(request.client.host).is_loopback
        except (ValueError,AttributeError):loopback=False
        if not self.enabled or not loopback or request.url.hostname not in ('127.0.0.1','localhost'):
            raise HTTPException(403,'Local session is unavailable.')
        if request.headers.get('sec-fetch-site') not in (None,'same-origin','none') or request.headers.get('x-satquery-request')!='1':
            raise HTTPException(403,'Same-origin application request required.')
        origin=request.headers.get('origin')
        if origin is not None and origin!=str(request.base_url).rstrip('/'):
            raise HTTPException(403,'Foreign origin denied.')
        if request.method not in ('GET','HEAD') and origin!=str(request.base_url).rstrip('/'):
            raise HTTPException(403,'Explicit same-origin request required.')
    def exchange(self,request,ticket):
        self.boundary(request)
        if not isinstance(ticket,str) or len(ticket)>128:raise HTTPException(401,'Invalid launch ticket.')
        with self.lock:
            self._expire();entry=self.tickets.pop(self.fingerprint(ticket),None)
            if not entry:raise HTTPException(401,'Launch ticket expired or already consumed.')
            if len(self.sessions)>=16:raise HTTPException(429,'Local session capacity reached.')
            value=secrets.token_urlsafe(32);self.sessions[self.fingerprint(value)]=(entry[0],time.monotonic()+8*3600)
            return value
    def user(self,request):
        self.boundary(request)
        with self.lock:
            self._expire();entry=self.sessions.get(self.fingerprint(request.cookies.get(COOKIE,'')))
            if not entry:raise HTTPException(401,'Local session expired. Relaunch from the local launcher.')
            return entry[0]
    def revoke(self,request):
        self.boundary(request)
        with self.lock:self.sessions.pop(self.fingerprint(request.cookies.get(COOKIE,'')),None)
