set -e
A=${EN_OUT:-./mascot-out}/assets/mascot
mkdir -p $A/gif
for spec in hello:4.8 idle:4.8 search:4.8 cite:4.8 unsure:4.8 sleep:3 guard:4.8; do
  k=${spec%%:*}; L=${spec##*:}
  rm -rf /tmp/cfr_$k
  python3 capture.py $(cd $A && pwd)/cu-$k.svg /tmp/cfr_$k $L 12 512 "#FBF1DA" >/dev/null
  ffmpeg -y -loglevel error -framerate 12 -i /tmp/cfr_$k/f%03d.png -vf "scale=320:320:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" -loop 0 $A/gif/cu-$k.gif
  echo $k $(du -k $A/gif/cu-$k.gif | cut -f1)KB
done
