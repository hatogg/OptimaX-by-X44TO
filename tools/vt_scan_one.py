"""Одноразово: завантажити вказаний файл на VirusTotal і показати, скільки рушіїв його чіпає. Потрібен VT_API_KEY."""
import os, sys, time, json, urllib.request

KEY = os.environ["VT_API_KEY"]
path = sys.argv[1]
size = os.path.getsize(path)

def req(url, data=None, method=None, ctype=None):
    h = {"x-apikey": KEY}
    if ctype:
        h["Content-Type"] = ctype
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    return json.load(urllib.request.urlopen(r, timeout=180))

# >32 МБ — через окремий upload_url
up = "https://www.virustotal.com/api/v3/files"
if size > 32 * 1024 * 1024:
    up = req("https://www.virustotal.com/api/v3/files/upload_url")["data"]
boundary = "----vt" + str(int(time.time()))
with open(path, "rb") as f:
    body = f.read()
pre = ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
       "Content-Type: application/octet-stream\r\n\r\n" % (boundary, os.path.basename(path))).encode()
post = ("\r\n--%s--\r\n" % boundary).encode()
aid = req(up, data=pre + body + post, method="POST", ctype="multipart/form-data; boundary=" + boundary)["data"]["id"]

for _ in range(40):
    a = req("https://www.virustotal.com/api/v3/analyses/" + aid)
    if a["data"]["attributes"]["status"] == "completed":
        break
    time.sleep(15)
st = a["data"]["attributes"]["stats"]
res = a["data"]["attributes"]["results"]
flag = {k: v["result"] for k, v in res.items() if v["category"] in ("malicious", "suspicious")}
sha = a["meta"]["file_info"]["sha256"]
total = sum(st.get(x, 0) for x in ("malicious", "suspicious", "undetected", "harmless", "timeout", "type-unsupported", "failure", "confirmed-timeout"))
print("FILE", os.path.basename(path))
print("SHA256", sha)
print("RESULT %d/%d engines flagged" % (st.get("malicious", 0) + st.get("suspicious", 0), total))
print("FLAGGED_BY", json.dumps(flag, ensure_ascii=False))
print("DEFENDER", res.get("Microsoft", {}).get("result"))
print("VT_LINK https://www.virustotal.com/gui/file/%s" % sha)
