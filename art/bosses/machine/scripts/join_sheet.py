"""python join_sheet.py <clip> <view> <of> [columns]   Joins previews/tiles/<clip>_<view>_NN.png into previews/grand_cacophony_<clip>_<view>.png with the time on each tile (plain Python + Pillow)."""
import json, os, sys
from PIL import Image, ImageDraw
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); c, v, of = sys.argv[1], sys.argv[2], int(sys.argv[3]); col = int(sys.argv[4]) if len(sys.argv) > 4 else 4
T = json.load(open(os.path.join(R, 'previews', 'tiles', f'{c}_{v}.json'))); W, H = 320, 333; rows = -(-of // col); S = Image.new('RGB', (W * col, H * rows))
for i in range(of):
    t = T[i]; im = Image.open(os.path.join(R, 'previews', 'tiles', f'{c}_{v}_{i:02d}.png')).convert('RGB').resize((W, H), Image.LANCZOS); ImageDraw.Draw(im).text((10, 8), f'{c}  {t:.2f} s', fill=(235, 220, 170), font_size=17); S.paste(im, (W * (i % col), H * (i // col)))
S.save(os.path.join(R, 'previews', f'grand_cacophony_{c}_{v}.png'), optimize=True); print('joined', S.size)
