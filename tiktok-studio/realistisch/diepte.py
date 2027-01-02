"""Maakt per foto in de huidige map b_<naam>.jpg en een dieptekaart d_<naam>.npy. Model: model/d.onnx (huggingface onnx-community/depth-anything-v2-small, onnx/model.onnx)."""
import cv2,glob,numpy as np,onnxruntime as o
s=o.InferenceSession('model/d.onnx')
for f in sorted(f for f in glob.glob('*.png') + glob.glob('*.jpg') if not f.startswith('b_') and f != 'cover.jpg'):
    im=cv2.imread(f); im=cv2.resize(im,(1188,2112),interpolation=cv2.INTER_LANCZOS4); cv2.imwrite('b_'+f[:-4]+'.jpg',im,[1,97]) 
    x=cv2.cvtColor(cv2.resize(im,(518,924)),cv2.COLOR_BGR2RGB).astype(np.float32)/255
    x=((x-[.485,.456,.406])/[.229,.224,.225]).astype(np.float32).transpose(2,0,1)[None]
    d=s.run(None,{'pixel_values':x})[0][0]; d=(d-np.percentile(d,1))/(np.percentile(d,99)-np.percentile(d,1)); d=np.clip(d,0,1)
    d=cv2.dilate(d,np.ones((7,7))); d=cv2.GaussianBlur(d,(0,0),5)
    np.save('d_'+f[:-4]+'.npy',cv2.resize(d,(1188,2112)).astype(np.float32)); print(f,end=' ',flush=True)
