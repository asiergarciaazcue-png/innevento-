import numpy as np;from scipy.io import wavfile
r,x=wavfile.read('mezcla.wav');t=np.arange(len(x))/r
g=np.interp(t,[0,28,36,60,96,128,160,172,180,230],[7,6.5,4.5,4,2.5,0,0,2,4,7]);y=x/32768*(10**(g/20))[:,None]*.6;print(abs(y).max())
wavfile.write('eq.wav',r,(y*(2**31-1)).astype(np.int32))
