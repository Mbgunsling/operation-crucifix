from kit import *; from PIL import ImageFont
REF = [('01_special_forces_helmet', 24, 22, 146, 335), ('02_officer_greatcoat', 24, 22, 144, 335), ('03_nightvision_commando', 20, 22, 146, 335), ('04_heavy_gunner', 205, 6, 472, 335), ('05_anthony_lehane', 18, 16, 152, 336), ('06_gasmask_trooper_g36', 22, 22, 200, 332)]
S = Image.new('RGB', (2060, 1660), (96, 104, 112)); d = ImageDraw.Draw(S); f = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 34); X = [10, 690, 1370]
for i, (n, *b) in enumerate(REF):
    x, y = X[i % 3], 10 + i // 3 * 680; R = Image.open(A.parent / 'refs/merczateers' / (n + '.webp')).convert('RGB'); k = R.width / 614; r = R.crop([int(v * k) for v in b]); r.thumbnail((250, 610), Image.LANCZOS); I = Image.open(A / 'drawn' / f'merc{i + 1}_front.png'); z = 5 if i != 3 else 4; J = I.resize((I.width * z, I.height * z), 0)
    d.text((x, y), str(i + 1), font=f, fill='white'); S.paste(r, (x, y + 46 + 610 - r.height)); S.paste(J, (x + 256, y + 660 - J.height), J)
d.rectangle((0, 1370, 2060, 1660), fill=(24, 30, 34)); x = 40
for i in range(6): I = Image.open(A / 'drawn' / f'merc{i + 1}_front.png'); J = I.resize((I.width * 2, I.height * 2), 0); S.paste(J, (x, 1640 - J.height), J); d.text((x + 40, 1376), str(i + 1), font=f, fill='white'); x += J.width + 120
S.save(A / 'sheets' / 'all_six.png')
