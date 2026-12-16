import math, html, os, sys

W, H = 841.0, 594.0
S = 0.4
FX, FY = 155.0, 380.0
TX, TY = 155.0, 215.0
LX, LY = 390.0, 380.0
SX, SY = 390.0, 215.0

LAYERS = {
    '图框':   dict(color=7, ltype='CONTINUOUS', lw=0.45, dash=None),
    '轮廓':   dict(color=7, ltype='CONTINUOUS', lw=0.30, dash=None),
    '虚线':   dict(color=7, ltype='HIDDEN',     lw=0.18, dash='4 2'),
    '中心线': dict(color=1, ltype='CENTER',     lw=0.18, dash='10 2 2 2'),
    '剖切线': dict(color=7, ltype='CENTER',     lw=0.35, dash='12 2 2 2'),
    '标注':   dict(color=7, ltype='CONTINUOUS', lw=0.18, dash=None),
    '文字':   dict(color=7, ltype='CONTINUOUS', lw=0.18, dash=None),
    '表格':   dict(color=7, ltype='CONTINUOUS', lw=0.22, dash=None),
    '剖面':   dict(color=8, ltype='CONTINUOUS', lw=0.12, dash=None),
}

def fmt(v):
    return f"{v:.3f}"

class Drawing:
    def __init__(self):
        self.ents = []
        self.svg = []
        self.layer_names = list(LAYERS.keys())
        self.font_style = 'HZ'

    # ---------- low level ----------
    def _ent(self, pairs):
        self.ents.append(pairs)

    def _stroke(self, layer):
        st = LAYERS.get(layer, LAYERS['轮廓'])
        col = {1: '#c00000', 8: '#666666'}.get(st['color'], '#000000')
        return col, st['lw'], st['dash']

    def line(self, x1, y1, x2, y2, layer='轮廓'):
        x1, y1, x2, y2 = round(x1,3), round(y1,3), round(x2,3), round(y2,3)
        self._ent([(0,'LINE'),(8,layer),(10,fmt(x1)),(20,fmt(y1)),(30,'0.0'),
                   (11,fmt(x2)),(21,fmt(y2)),(31,'0.0')])
        col, lw, dash = self._stroke(layer)
        da = f' stroke-dasharray="{dash}"' if dash else ''
        self.svg.append(f'<line x1="{x1:.3f}" y1="{H-y1:.3f}" x2="{x2:.3f}" y2="{H-y2:.3f}" '
                        f'stroke="{col}" stroke-width="{lw}"{da}/>')

    def rect(self, x1, y1, x2, y2, layer='轮廓'):
        self.line(x1,y1,x2,y1,layer)
        self.line(x2,y1,x2,y2,layer)
        self.line(x2,y2,x1,y2,layer)
        self.line(x1,y2,x1,y1,layer)

    def circle(self, cx, cy, r, layer='轮廓', dashed=False):
        cx, cy, r = round(cx,3), round(cy,3), round(r,3)
        lay = '虚线' if dashed else layer
        self._ent([(0,'CIRCLE'),(8,lay),(10,fmt(cx)),(20,fmt(cy)),(30,'0.0'),(40,fmt(r))])
        col, lw, dash = self._stroke(lay)
        da = f' stroke-dasharray="{dash}"' if dash else ''
        self.svg.append(f'<circle cx="{cx:.3f}" cy="{H-cy:.3f}" r="{r:.3f}" fill="none" '
                        f'stroke="{col}" stroke-width="{lw}"{da}/>')

    def arc(self, cx, cy, r, a1, a2, layer='轮廓', dashed=False):
        cx, cy, r = round(cx,3), round(cy,3), round(r,3)
        lay = '虚线' if dashed else layer
        a1 = a1 % 360.0
        a2 = a2 % 360.0
        self._ent([(0,'ARC'),(8,lay),(10,fmt(cx)),(20,fmt(cy)),(30,'0.0'),
                   (40,fmt(r)),(50,fmt(a1)),(51,fmt(a2))])
        col, lw, dash = self._stroke(lay)
        da = f' stroke-dasharray="{dash}"' if dash else ''
        # SVG arc: CAD angles CCW from +X, SVG y flipped
        # Determine sweep; go CCW in CAD => in SVG (flipped) this is clockwise? Use large-arc and sweep=0.
        # Compute CCW span from a1 to a2
        span = (a2 - a1) % 360.0
        if span == 0:
            span = 360.0
        x1 = cx + r * math.cos(math.radians(a1))
        y1 = cy + r * math.sin(math.radians(a1))
        x2 = cx + r * math.cos(math.radians(a2))
        y2 = cy + r * math.sin(math.radians(a2))
        large = 1 if span > 180 else 0
        # In SVG y is flipped; CAD CCW becomes visual CW? For arc path, sweep=0 is CCW in SVG coords.
        # Start at a1, end at a2; with flipped y, increasing CAD angle appears clockwise visually.
        # We want visual clockwise => sweep=1 in SVG (positive-angle direction in screen coords).
        self.svg.append(f'<path d="M {x1:.3f} {H-y1:.3f} A {r:.3f} {r:.3f} 0 {large} 0 {x2:.3f} {H-y2:.3f}" '
                        f'fill="none" stroke="{col}" stroke-width="{lw}"{da}/>')

    def solid(self, pts, layer='标注', color=None):
        # pts: list of (x,y), triangle or quad; DXF SOLID expects 4 points
        p = [(round(x,3), round(y,3)) for x,y in pts]
        while len(p) < 4:
            p.append(p[-1])
        vals = []
        for i,(x,y) in enumerate(p[:4]):
            vals += [(10+i, fmt(x)), (20+i, fmt(y)), (30+i, '0.0')]
        self._ent([(0,'SOLID'),(8,layer)] + vals)
        col, lw, dash = self._stroke(layer)
        fill = color or '#000000'
        pts_str = ' '.join(f'{x:.3f},{H-y:.3f}' for x,y in p[:3] if True)
        # DXF SOLID with 4th point same as 3rd for triangle; SVG polygon of first 3
        tri = p[:3] if len(set(p[:3])) >= 3 else p[:4]
        pts_str = ' '.join(f'{x:.3f},{H-y:.3f}' for x,y in tri)
        self.svg.append(f'<polygon points="{pts_str}" fill="{fill}" stroke="none"/>')

    def arrow(self, tipx, tipy, dir_deg, length=2.5, width=0.9, layer='标注'):
        """Arrow with tip at (tipx,tipy); base lies in direction dir_deg from tip."""
        a = math.radians(dir_deg)
        bx = tipx + length * math.cos(a)
        by = tipy + length * math.sin(a)
        px = -math.sin(a) * width / 2.0
        py =  math.cos(a) * width / 2.0
        self.solid([(tipx,tipy),(bx+px,by+py),(bx-px,by-py)], layer)

    def text(self, x, y, s, h=3.2, layer='文字', align='left', valign='baseline',
             rot=0.0, width_factor=1.0, bold=False):
        s = str(s)
        lines = s.split('\n')
        # DXF
        ha = {'left':0, 'center':1, 'right':2}[align]
        va = {'baseline':0, 'bottom':1, 'middle':2, 'top':3}[valign]
        for i, line in enumerate(lines):
            yy = y - i * (h * 1.55)  # multi-line baseline spacing
            self._ent([(0,'TEXT'),(8,layer),(10,fmt(x)),(20,fmt(yy)),(30,'0.0'),
                       (40,fmt(h)),(1,line),(7,self.font_style),(50,fmt(rot)),
                       (41,fmt(width_factor)),(72,str(ha)),(73,str(va)),
                       (11,fmt(x)),(21,fmt(yy)),(31,'0.0')])
        # SVG
        anchor = {'left':'start', 'center':'middle', 'right':'end'}[align]
        dom = {'baseline':'alphabetic', 'bottom':'text-after-edge',
               'middle':'central', 'top':'hanging'}[valign]
        weight = ' font-weight="bold"' if bold else ''
        tr = f' transform="rotate({-rot:.3f} {x:.3f} {H-y:.3f})"' if rot else ''
        for i, line in enumerate(lines):
            yy = y - i * (h * 1.55)
            self.svg.append(f'<text x="{x:.3f}" y="{H-yy:.3f}" font-family="SimSun, Microsoft YaHei, sans-serif" '
                            f'font-size="{h*1.05:.3f}" text-anchor="{anchor}" dominant-baseline="{dom}"{weight}{tr}>'
                            f'{html.escape(line)}</text>')

    def hatch_rect(self, x1, y1, x2, y2, spacing=2.2, angle=45, layer='剖面'):
        """Hatch rectangle with parallel lines; angle 45 => slope +1, -45 => slope -1."""
        if x2 < x1: x1, x2 = x2, x1
        if y2 < y1: y1, y2 = y2, y1
        step = spacing * math.sqrt(2.0)
        if angle == 45:
            # y = x + b, b = y - x
            b = y1 - x2
            while b <= y2 - x1 + 1e-9:
                lo = max(x1, y1 - b)
                hi = min(x2, y2 - b)
                if hi - lo > 0.15:
                    self.line(lo, lo + b, hi, hi + b, layer)
                b += step
        elif angle == -45:
            # y = -x + c
            c = x1 + y1
            while c <= x2 + y2 + 1e-9:
                lo = max(x1, c - y2)
                hi = min(x2, c - y1)
                if hi - lo > 0.15:
                    self.line(lo, -lo + c, hi, -hi + c, layer)
                c += step
        else:
            raise ValueError('angle must be ±45')

    # ---------- drafting helpers ----------
    def center_h(self, x1, x2, y):
        self.line(x1, y, x2, y, '中心线')

    def center_v(self, x, y1, y2):
        self.line(x, y1, x, y2, '中心线')

    def cross(self, cx, cy, r):
        self.center_h(cx-r, cx+r, cy)
        self.center_v(cx, cy-r, cy+r)

    def dim_h(self, x1, y1, x2, y2, ydim, text, h=3.2, layer='标注'):
        if y1 > ydim:
            yext = ydim - 2.0
        else:
            yext = ydim + 2.0
        self.line(x1, y1, x1, yext, layer)
        self.line(x2, y2, x2, yext, layer)
        self.line(x1, ydim, x2, ydim, layer)
        self.arrow(x1, ydim, 0.0, layer=layer)
        self.arrow(x2, ydim, 180.0, layer=layer)
        self.text((x1+x2)/2.0, ydim + 1.1, text, h=h, layer=layer,
                  align='center', valign='bottom')

    def dim_v(self, x1, y1, x2, y2, xdim, text, side='left', h=3.2, layer='标注'):
        if side == 'left':
            xext = xdim + 2.0
            tx = xdim - 1.8
        else:
            xext = xdim - 2.0
            tx = xdim + 1.8
        self.line(x1, y1, xext, y1, layer)
        self.line(x2, y2, xext, y2, layer)
        self.line(xdim, y1, xdim, y2, layer)
        self.arrow(xdim, y1, 90.0, layer=layer)
        self.arrow(xdim, y2, 270.0, layer=layer)
        # rotated 90 deg; place text just beside dimension line
        self.text(tx, (y1+y2)/2.0, text, h=h, layer=layer,
                  align='center', valign='bottom', rot=90.0)

    def balloon(self, num, bx, by, fx, fy, r=4.2):
        self.circle(bx, by, r, '标注')
        self.text(bx, by, str(num), h=3.0, layer='标注', align='center', valign='middle')
        dx, dy = fx-bx, fy-by
        d = math.hypot(dx, dy)
        if d > r:
            sx = bx + dx/d*r
            sy = by + dy/d*r
            self.line(sx, sy, fx, fy, '标注')
            # arrow at feature, base toward balloon
            ang = math.degrees(math.atan2(sy-fy, sx-fx))
            self.arrow(fx, fy, ang, length=2.2, width=0.8)

    def callout(self, text, tx, ty, fx, fy, align='left', h=2.9):
        self.text(tx, ty, text, h=h, layer='标注', align=align, valign='middle')
        # start at end of text approx
        if align == 'left':
            sx = tx + len(text) * h * 0.55
        elif align == 'right':
            sx = tx - len(text) * h * 0.55
        else:
            sx = tx
        self.line(sx, ty, fx, fy, '标注')
        ang = math.degrees(math.atan2(ty-fy, sx-fx))
        self.arrow(fx, fy, ang, length=2.2, width=0.8)

    # ---------- DXF / SVG output ----------
    def save_dxf(self, path):
        out = []
        def w(*vals):
            for v in vals:
                out.append(str(v))
        w(0,'SECTION',2,'HEADER')
        w(9,'$ACADVER',1,'AC1009')
        w(9,'$DWGCODEPAGE',3,'ANSI_936')
        w(9,'$INSBASE',10,'0.0',20,'0.0',30,'0.0')
        w(9,'$EXTMIN',10,'0.0',20,'0.0',30,'0.0')
        w(9,'$EXTMAX',10,fmt(W),20,fmt(H),30,'0.0')
        w(9,'$LIMMIN',10,'0.0',20,'0.0')
        w(9,'$LIMMAX',10,fmt(W),20,fmt(H))
        w(9,'$LTSCALE',40,'1.0')
        w(9,'$TEXTSTYLE',7,'HZ')
        w(9,'$CLAYER',8,'0')
        w(9,'$CELTYPE',6,'BYLAYER')
        w(0,'ENDSEC')
        # TABLES
        w(0,'SECTION',2,'TABLES')
        # LTYPE
        w(0,'TABLE',2,'LTYPE',70,'4')
        w(0,'LTYPE',2,'CONTINUOUS',70,'0',3,'Solid line',72,'65',73,'0',40,'0.0')
        w(0,'LTYPE',2,'CENTER',70,'0',3,'Center ____ _ ____',72,'65',73,'4',40,'28.0',
          49,'20.0',49,'-3.0',49,'2.0',49,'-3.0')
        w(0,'LTYPE',2,'HIDDEN',70,'0',3,'Hidden __ __ __',72,'65',73,'2',40,'6.0',
          49,'3.0',49,'-3.0')
        w(0,'LTYPE',2,'DASHED',70,'0',3,'Dashed __ __ __',72,'65',73,'2',40,'12.0',
          49,'8.0',49,'-4.0')
        w(0,'ENDTAB')
        # LAYER
        layer_defs = [('0',7,'CONTINUOUS')] + [(name, st['color'], st['ltype']) for name, st in LAYERS.items()]
        w(0,'TABLE',2,'LAYER',70,str(len(layer_defs)))
        for name, color, ltype in layer_defs:
            w(0,'LAYER',2,name,70,'0',62,str(color),6,ltype)
        w(0,'ENDTAB')
        # STYLE
        w(0,'TABLE',2,'STYLE',70,'2')
        w(0,'STYLE',2,'STANDARD',70,'0',40,'0.0',41,'1.0',50,'0.0',71,'0',42,'2.5',3,'txt',4,'')
        w(0,'STYLE',2,'HZ',70,'0',40,'0.0',41,'1.0',50,'0.0',71,'0',42,'3.5',3,'simsun.ttc',4,'')
        w(0,'ENDTAB')
        w(0,'ENDSEC')
        w(0,'SECTION',2,'BLOCKS',0,'ENDSEC')
        w(0,'SECTION',2,'ENTITIES')
        for ent in self.ents:
            for code, val in ent:
                out.append(str(code))
                out.append(str(val))
        w(0,'ENDSEC')
        w(0,'EOF')
        text = '\n'.join(out) + '\n'
        with open(path, 'w', encoding='gbk', errors='replace', newline='\n') as f:
            f.write(text)

    def save_svg(self, path):
        head = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W*2:.0f}" height="{H*2:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">
<rect x="0" y="0" width="{W:.0f}" height="{H:.0f}" fill="#ffffff"/>
<g stroke-linecap="round" stroke-linejoin="round">
'''
        tail = '</g>\n</svg>\n'
        with open(path, 'w', encoding='utf-8') as f:
            f.write(head + '\n'.join(self.svg) + '\n' + tail)


# ---------------- drawing content ----------------
