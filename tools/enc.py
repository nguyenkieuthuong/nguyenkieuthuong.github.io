import os,sys,json,base64,hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
pw=os.environ['NOIBO_PW'].encode();src,dst=sys.argv[1],sys.argv[2]
salt=hashlib.sha256(b'kieuthuong-noibo-v1').digest()[:16];IT=600000
key=PBKDF2HMAC(algorithm=hashes.SHA256(),length=32,salt=salt,iterations=IT).derive(pw)
iv=os.urandom(12);ct=AESGCM(key).encrypt(iv,open(src,'rb').read(),None)
b=lambda x:base64.b64encode(x).decode()
json.dump({'s':b(salt),'iv':b(iv),'it':IT,'c':b(ct)},open(dst,'w'))
