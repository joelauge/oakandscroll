import time, ad, music, mix, subprocess, os
for tag,(W,H) in {'9x16':(1080,1920),'4x5':(1080,1350)}.items():
    sc,VA,D,END=ad.build(W,H,offer=True); t=time.time()
    sc.render(f'out/adoffer-{tag}-picture.mp4',0,END,crf=17,preset='veryfast'); print(tag,round(time.time()-t),flush=True)
music.make(END+0.5,'out/music-adoffer.wav',seed=11,chord_len=4.0)
mix.mix(list(zip(ad.LINES_OFFER,VA)),'out/music-adoffer.wav',END,'out/adoffer-audio.m4a',music_db=-15.0,duck_db=-8.0)
for tag in ('9x16','4x5'):
    out=f'out/Debt Payoff Tracker - 16s review offer ad - {tag}.mp4'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'out/adoffer-{tag}-picture.mp4','-i','out/adoffer-audio.m4a','-map','0:v','-map','1:a','-c','copy','-shortest','-movflags','+faststart',out+'.tmp.mp4'],check=True)
    os.replace(out+'.tmp.mp4',out)
print('done')
