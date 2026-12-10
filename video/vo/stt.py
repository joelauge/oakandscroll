import sys, json, base64, urllib.request
KEY = [l.split('=',1)[1].strip() for l in open('/root/.secrets/oakandscroll.env') if l.startswith('GEMINI_API_KEY=')][0]
def stt(path, model='gemini-3.5-flash'):
    b = base64.b64encode(open(path,'rb').read()).decode()
    body={"contents":[{"parts":[{"inline_data":{"mime_type":"audio/wav","data":b}},{"text":"Transcribe this audio verbatim, with approximate timestamps [m:ss] at each sentence start. Note any long pauses."}]}]}
    req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",data=json.dumps(body).encode(),headers={"Content-Type":"application/json","x-goog-api-key":KEY})
    d=json.load(urllib.request.urlopen(req,timeout=180)); return d['candidates'][0]['content']['parts'][0]['text']
print(stt(sys.argv[1]))
