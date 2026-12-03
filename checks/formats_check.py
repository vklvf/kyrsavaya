from pathlib import Path
import io,sys,tempfile,struct,zlib,concurrent.futures,hashlib,json
from PIL import Image
b=Path(__file__).resolve().parent;sys.path.insert(0,str(b.parent))
from app import app,LIMIT
png=(b/'form.png').read_bytes();pdf=(b/'cover.pdf').read_bytes()
j=io.BytesIO();Image.open(b/'form.png').convert('RGB').save(j,'JPEG');jpeg=j.getvalue()
def padded(n):
 data=b'Comment\0'+b'A'*(n-len(png)-20)
 chunk=b'tEXt'+data
 return png[:-12]+struct.pack('>I',len(data))+chunk+struct.pack('>I',zlib.crc32(chunk))+png[-12:]
with tempfile.TemporaryDirectory() as directory:
 app.config['UPLOAD_DIR']=directory
 def send(pair):
  name,body=pair
  with app.test_client() as c:
   r=c.post('/api/uploads',data={'file':(io.BytesIO(body),name)})
   if r.status_code==201:
    f=Path(directory)/(r.json['id']+Path(name).suffix)
    assert f.read_bytes()==body
   return [name,len(body),r.status_code]
 result=[send(x) for x in [('Титул.pdf',pdf),('Форма.png',png),('Форма.jpg',jpeg)]]
 for n in [LIMIT-1,LIMIT,LIMIT+1]:
  body=padded(n);assert len(body)==n
  Image.open(io.BytesIO(body)).verify()
  result.append(send(('Граница.png',body)))
 before=len(list(Path(directory).iterdir()))
 with concurrent.futures.ThreadPoolExecutor(4) as pool:
  concurrent=list(pool.map(send,[('Форма.png',png)]*8))
 assert all(x[-1]==201 for x in concurrent) and len(list(Path(directory).iterdir()))==before+8

 print(result,'Concurrent: 8/8 distinct')
