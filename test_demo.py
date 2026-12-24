import json,time,urllib.request,urllib.error
def call(path,data=None):
    req=urllib.request.Request("http://127.0.0.1:8765/"+path,json.dumps(data).encode() if data else None,{"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req))
s=call("state")
p=dict(src=s["src"],rev=s["rev"])
p2=call("save",p)
try:
    call("save",p)
    raise AssertionError("Stale save accepted")
except urllib.error.HTTPError as e:
    assert e.code==409
call("review",dict(src=p["src"],rev=p2["rev"]))
for _ in range(50):
    v,status,msg=call("state")["jobs"][0]
    if status=="done": break
    time.sleep(.2)
assert status=="done" and v==p2["rev"]
print(status,msg)
