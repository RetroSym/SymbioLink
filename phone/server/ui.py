# The SymbioLink phone screen (0.7.1, Status reworked in 0.7.5): tabs Status /
# Activity / Settings, a Paired PCs page and a pairing sheet. Pure drawing + input logic over a
# canvas-like object (PyS60 Canvas or graphics.Image), so it runs in the PC
# tests with a fake canvas.
#
# Sizes come from the canvas: u = min(w, h) / 240, so 240x320 keypad phones
# and 360x640 / 640x360 touch phones get the same layout, scaled; landscape
# puts the status light beside the cards.
#
# Input: keys everywhere (left/right = tab, up/down = focus, select =
# activate, Back = leave a page). Touch arrives only on runtimes whose Canvas
# delivers pointer events (PyS60 2.x: key_codes.EButton1Down/EDrag/
# EButton1Up with ev['pos']); PyS60 1.4.5 has none, so there the Options
# menu and the keys stay the way in. Python 2.2 syntax.

import time

# graphics font flags (the same values in PyS60 1.4.5 and 2.0). Without
# FONT_ANTIALIAS Symbian draws text with 1-bit glyphs, which is what made
# 0.7.5 look jagged on the 808's 360x640 screen.
FONT_BOLD = 1
FONT_ANTIALIAS = 16

BG = 0x000000
CARD = 0x12141A
LINE = 0x20232C
FG = 0xF2F4F8
SUB = 0x8C93A3
ACC = 0x3DDC84
ONACC = 0x03170B
AMBER = 0xF0B429
RED = 0xFF6B6B
OFF = 0x2B2F3A
GREY = 0x5A6070
FOCUS = 0x7C83FF

TABS = (u'Status', u'Activity', u'Settings')
VIA = {'tcp': u'Wi-Fi', 'usb': u'USB', 'bt': u'Bluetooth'}
BARS = 20
MAX_ACTIVITY = 20
DETAIL_KEYS = ('path', 'key', 'uid', 'name', 'text', 'format')

# Activity rows in words (0.7.5); an op not listed shows as its name.
OP_WORDS = {
    'caps': u'Read phone info', 'hello': u'PC said hello', 'info': u'Read phone info',
    'battery': u'Read the battery', 'fs.list': u'Listed a folder',
    'fs.read': u'Sent a file to the PC', 'fs.write': u'Received a file',
    'fs.write.end': u'Received a file', 'fs.mkdir': u'Made a folder',
    'fs.rm': u'Deleted a file', 'screen.capture': u'Took a screenshot',
    'screen.frame': u'Sent a screen frame', 'screen.stream': u'Mirroring the screen',
    'input.key': u'Pressed a key', 'input.text': u'Typed text',
    'input.touch': u'Touched the screen', 'input.tap': u'Tapped the screen',
    'input.swipe': u'Swiped the screen', 'pkg.install': u'Installed an app',
    'pkg.uninstall': u'Removed an app', 'app.list': u'Listed apps',
    'app.start': u'Opened an app', 'proc.list': u'Listed processes',
    'proc.kill': u'Closed a process', 'sys.bootstart': u'Changed start at boot',
    'net.ap': u'Changed the Wi-Fi network', 'log.read': u'Read a log',
    'log.list': u'Listed logs', 'clip.get': u'Read the clipboard',
    'clip.set': u'Set the clipboard', 'events.subscribe': u'Watching SMS and calls',
    'sms.list': u'Read messages', 'sms.send': u'Sent an SMS',
    'contacts.list': u'Read contacts', 'contacts.export': u'Exported contacts',
    'contacts.import': u'Imported contacts', 'py.exec': u'Ran a Python command',
    'camera.snap': u'Took a photo', 'audio.record': u'Recording sound',
    'chan.open': u'Port forwarding', 'chan.listen': u'Port forwarding',
}


def op_words(op):
    try:
        return OP_WORDS[op]
    except KeyError:
        return u'%s' % op


def scale(color, k):
    r = (color >> 16) & 255
    g = (color >> 8) & 255
    b = color & 255
    return (int(r * k) << 16) | (int(g * k) << 8) | int(b * k)


def fmt_bytes(n):
    if n < 1024:
        return u'%d B' % n
    if n < 1048576:
        return u'%d KB' % (n / 1024)
    return u'%.1f MB' % (n / 1048576.0)


def op_detail(op, args):
    """A short text for an Activity row."""
    try:
        if args.has_key('x') and args.has_key('y'):
            return u'%s, %s' % (args['x'], args['y'])
        if args.has_key('x1'):
            return u'%s,%s to %s,%s' % (args.get('x1'), args.get('y1'),
                                        args.get('x2'), args.get('y2'))
        for k in DETAIL_KEYS:
            if args.has_key(k):
                v = args[k]
                if k == 'text':
                    return u'%d characters' % len(v)
                return u'%s' % v
    except Exception:
        pass
    return u''


class Painter(object):
    """Thin wrapper: font sizes in pixels, smooth shapes where the runtime
    can, guarded optional calls.

    face: the font name the app picked (appuifw.available_fonts()).
    gfx: the graphics module, or None (PC tests): with it, discs, pills and
    rounded cards are drawn antialiased, by blitting a solid image through
    an 8-bit mask (mode 'L'). cache: a dict kept by the Ui between frames
    for those masks and for what the runtime turned out not to support."""

    def __init__(self, c, face=None, gfx=None, cache=None):
        self.c = c
        self.face = face or u'normal'
        self.gfx = gfx
        if cache is None:
            cache = {}
        self.cache = cache

    def font(self, size, bold=0):
        if self.cache.get('fontmode', 0) == 0:
            flags = FONT_ANTIALIAS
            if bold:
                flags = flags | FONT_BOLD
            return (self.face, int(size), flags)
        return (u'normal', int(size))

    def _text(self, pos, s, color, size, bold):
        while 1:
            mode = self.cache.get('fontmode', 0)
            try:
                if mode >= 2:
                    self.c.text(pos, s, fill=color)
                else:
                    self.c.text(pos, s, fill=color, font=self.font(size, bold))
                return
            except Exception:
                if mode >= 2:
                    raise
                self.cache['fontmode'] = mode + 1

    def text(self, x, y, s, color, size, bold=0):
        """y is the top of the text line (the canvas wants the baseline)."""
        s = u'%s' % s
        base = int(y + size * 0.8)
        self._text((int(x), base), s, color, size, bold)

    def width(self, s, size, bold=0):
        try:
            box = self.c.measure_text(u'%s' % s, font=self.font(size, bold))[0]
            return box[2] - box[0]
        except Exception:
            return int(len(s) * size * 0.55)

    def fit(self, s, size, maxw, bold=0):
        s = u'%s' % s
        if self.width(s, size, bold) <= maxw:
            return s
        while len(s) > 1 and self.width(s + u'..', size, bold) > maxw:
            s = s[:-1]
        return s + u'..'

    def rect(self, x1, y1, x2, y2, fill=None, outline=None, width=1):
        box = (int(x1), int(y1), int(x2), int(y2))
        if fill is not None:
            self.c.rectangle(box, outline=outline or fill, fill=fill)
        elif outline is not None:
            try:
                self.c.rectangle(box, outline=outline, width=int(width))
            except Exception:
                self.c.rectangle(box, outline=outline)

    def circle(self, cx, cy, r, color):
        self.c.ellipse((int(cx - r), int(cy - r), int(cx + r), int(cy + r)),
                       outline=color, fill=color)

    def line(self, pts, color, width):
        flat = []
        for x, y in pts:
            flat.append((int(x), int(y)))
        try:
            self.c.line(flat, outline=color, width=int(width))
        except Exception:
            self.c.line(flat, outline=color)

    # ------------------------------------------------- antialiased shapes
    def _mask(self, r):
        """A 2r x 2r 8-bit mask of a disc: 255 inside, the covered share
        of each rim pixel on the edge, 0 outside. Made once per radius."""
        key = ('mask', r)
        mask = self.cache.get(key)
        if mask is not None:
            return mask
        d = 2 * r
        mask = self.gfx.Image.new((d, d), 'L')
        mask.clear(0)
        rr = r + 0.5
        for j in range(r):
            dy = r - (j + 0.5)
            i = 0
            while i < r:
                dx = r - (i + 0.5)
                a = rr - (dx * dx + dy * dy) ** 0.5
                if a >= 1:
                    break
                if a > 0:
                    v = int(a * 255)
                    v = (v << 16) | (v << 8) | v
                    for px, py in ((i, j), (d - 1 - i, j), (i, d - 1 - j),
                                   (d - 1 - i, d - 1 - j)):
                        mask.point((px, py), outline=v)
                i = i + 1
            # the fully covered middle of this row and of its mirror row
            if i < d - i:
                mask.rectangle((i, j, d - i, j + 1), outline=0xFFFFFF, fill=0xFFFFFF)
                mask.rectangle((i, d - 1 - j, d - i, d - j), outline=0xFFFFFF,
                               fill=0xFFFFFF)
        self.cache[key] = mask
        return mask

    def _solid(self, r, color):
        key = ('solid', r, color)
        img = self.cache.get(key)
        if img is None:
            try:
                img = self.gfx.Image.new((2 * r, 2 * r), 'RGB')
            except Exception:
                img = self.gfx.Image.new((2 * r, 2 * r))
            img.clear(color)
            self.cache[key] = img
        return img

    def _blit_disc(self, x, y, r, color, source=None):
        """Blit the r disc (or the source part of it) at x, y through its
        mask. 0 where this runtime cannot; then plain shapes from now on."""
        if self.gfx is None or self.cache.get('noaa'):
            return 0
        try:
            mask = self._mask(r)
            img = self._solid(r, color)
            if source is None:
                self.c.blit(img, target=(int(x), int(y)), mask=mask)
            else:
                self.c.blit(img, target=(int(x), int(y)), source=source, mask=mask)
            return 1
        except Exception:
            self.cache['noaa'] = 1
            return 0

    def disc(self, cx, cy, r, color):
        """A filled circle, antialiased where the runtime can."""
        r = int(r)
        if r < 2 or not self._blit_disc(cx - r, cy - r, r, color):
            self.circle(cx, cy, r, color)

    def rrect(self, x1, y1, x2, y2, r, color):
        """A filled rectangle with rounded corners of radius r."""
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        r = int(min(r, (x2 - x1) / 2, (y2 - y1) / 2))
        if r < 2:
            self.rect(x1, y1, x2, y2, fill=color)
            return
        self.rect(x1 + r, y1, x2 - r, y2, fill=color)
        self.rect(x1, y1 + r, x1 + r, y2 - r, fill=color)
        self.rect(x2 - r, y1 + r, x2, y2 - r, fill=color)
        d = 2 * r
        corners = ((x1, y1, (0, 0, r, r)), (x2 - r, y1, (r, 0, d, r)),
                   (x1, y2 - r, (0, r, r, d)), (x2 - r, y2 - r, (r, r, d, d)))
        for x, y, src in corners:
            if not self._blit_disc(x, y, r, color, src):
                # plain fallback: a circle centred on the corner's inner point
                cx, cy = x, y
                if src[0] == 0:
                    cx = x + r
                if src[1] == 0:
                    cy = y + r
                self.circle(cx, cy, r, color)

    def rframe(self, x1, y1, x2, y2, r, color, inside, width=1):
        """A rounded outline: color, then the inside filled with inside."""
        self.rrect(x1, y1, x2, y2, r, color)
        w = max(1, int(width))
        self.rrect(x1 + w, y1 + w, x2 - w, y2 - w, max(0, r - w), inside)


class Ui(object):
    def __init__(self, app):
        self.app = app
        self.tab = 0
        self.page = None              # 'paired' or None
        self.focus = {0: 0, 2: 0, 'paired': 0, 'sheet': 0}   # Status: Wi-Fi row
        self.scroll = {}
        self.max_scroll = {}
        self.hits = []                # (x1, y1, x2, y2, action)
        self.order = []               # [(action, (x1, y1, x2, y2))] focusable
        self.area = (0, 0)            # content top, bottom
        self.traffic = []
        self.last_rx = 0
        self.last_tx = 0
        self.activity = []            # (time, op, detail)
        self.drag = None
        self.u = 1.0
        # Touch phones (0.7.5): no focus ring until a key is pressed. The app
        # sets this from the device profile; a tap sets it, a key clears it.
        self.touch_mode = 0
        # Set by the app (0.7.6): the font name to draw with and the
        # graphics module for smooth shapes; None keeps plain shapes.
        self.face = u'normal'
        self.gfx = None
        self.paint_cache = {}

    # ------------------------------------------------------------ state
    def view(self):
        if self.app.pair_code:
            return 'sheet'
        if self.page:
            return self.page
        return self.tab

    def note_op(self, op, args):
        """Rows are (time, words, detail, op, count); a repeat of the last
        op (a file sent in chunks, a key held) updates that row."""
        try:
            detail = op_detail(op, args or {})
        except Exception:
            detail = u''
        now = time.strftime('%H:%M:%S')
        op = u'%s' % op
        if self.activity and self.activity[0][3] == op:
            last = self.activity[0]
            self.activity[0] = (now, last[1], detail or last[2], op, last[4] + 1)
            return
        self.activity.insert(0, (now, op_words(op), detail, op, 1))
        del self.activity[MAX_ACTIVITY:]

    def ip(self):
        """The phone's Wi-Fi address as text, or u'' (linkserver.ip)."""
        v = getattr(self.app, 'ip', u'')
        if type(v) is type(u'') or type(v) is type(''):
            return u'%s' % v
        return u''

    def sample(self):
        rx, tx = self.app.rx, self.app.tx
        d = (rx - self.last_rx) + (tx - self.last_tx)
        if d < 0:
            d = 0
        self.last_rx, self.last_tx = rx, tx
        self.traffic.append(d)
        del self.traffic[:-BARS]

    def client(self):
        """(name, via text, trusted) of the connected PC, or None."""
        app = self.app
        if app.conn is None:
            return None
        sess = app.sess or {}
        name = None
        pc_id = sess.get('pc_id')
        try:
            if pc_id and app.auth.keys.has_key(pc_id):
                name = app.auth.keys[pc_id][1]
        except Exception:
            name = None
        if name:
            try:
                name = name.decode('utf-8', 'replace')
            except Exception:
                pass
        else:
            name = u'PC'
        return name, VIA.get(sess.get('via'), u'Wi-Fi'), sess.get('trusted')

    # ------------------------------------------------------------ input
    def key(self, name):
        """left/right/up/down/select. Returns 1 when the screen changed."""
        v = self.view()
        if self.touch_mode:
            # the first key on a touch phone only shows the focus ring
            self.touch_mode = 0
            if self.order and name != 'left' and name != 'right':
                return 1
        if name == 'left' or name == 'right':
            if v == 'sheet':
                return 0
            if self.page:
                if name == 'left':
                    self.page = None
                    return 1
                return 0
            step = 1
            if name == 'left':
                step = -1
            self.tab = (self.tab + step) % len(TABS)
            return 1
        if name == 'up' or name == 'down':
            n = len(self.order)
            if n == 0:
                # nothing focusable (Activity): scroll
                step = int(30 * self.u)
                if name == 'up':
                    step = -step
                self.set_scroll(v, self.scroll.get(v, 0) + step)
                return 1
            i = self.focus.get(v, 0)
            if name == 'up':
                i = max(0, i - 1)
            else:
                i = min(n - 1, i + 1)
            self.focus[v] = i
            self.reveal(v, self.order[i][1])
            return 1
        if name == 'select':
            i = self.focus.get(v, 0)
            if 0 <= i < len(self.order):
                self.activate(self.order[i][0])
                return 1
        return 0

    def back(self):
        """Back softkey: leave a page. 0 = nothing to leave (exit the app)."""
        if self.page and not self.app.pair_code:
            self.page = None
            return 1
        return 0

    def set_scroll(self, v, s):
        s = min(max(0, s), self.max_scroll.get(v, 0))
        self.scroll[v] = s

    def reveal(self, v, box):
        top, bottom = self.area
        s = self.scroll.get(v, 0)
        if box[3] > bottom:
            self.set_scroll(v, s + box[3] - bottom + int(6 * self.u))
        elif box[1] < top:
            self.set_scroll(v, s - (top - box[1]) - int(6 * self.u))

    def pointer(self, kind, x, y):
        """kind 'down', 'drag' or 'up' (screen pixels). 1 = redraw."""
        v = self.view()
        if kind == 'down':
            self.touch_mode = 1
            self.drag = [x, y, self.scroll.get(v, 0), 0]
            return 0
        if self.drag is None:
            return 0
        if kind == 'drag':
            dy = y - self.drag[1]
            if self.drag[3] or abs(dy) > 10 * self.u:
                self.drag[3] = 1
                self.set_scroll(v, self.drag[2] - dy)
                return 1
            return 0
        moved = self.drag[3]
        self.drag = None
        if moved:
            return 1
        hits = self.hits[:]
        hits.reverse()               # the last drawn (sheet) wins
        for x1, y1, x2, y2, action in hits:
            if x1 <= x <= x2 and y1 <= y <= y2:
                self.activate(action)
                return 1
        return 0

    def activate(self, action):
        app = self.app
        v = self.view()
        for i in range(len(self.order)):
            if self.order[i][0] == action:
                self.focus[v] = i
        if action[:4] == 'tab:':
            self.tab = int(action[4:])
            self.page = None
        elif action == 'chip:usb' or action == 'set:usb':
            app.start_usb(1)
        elif action == 'chip:wifi' or action == 'set:announce':
            app.toggle_announce()
        elif action == 'chip:bt' or action == 'set:bt':
            if app.bt_enabled():
                app.bt_off()
            else:
                app.bt_on()
        elif action == 'set:wifi':
            app.choose_wifi()
        elif action == 'set:port':
            app.choose_port()
        elif action == 'set:boot':
            app.set_bootstart(not self.boot_on())
        elif action == 'set:paired':
            self.page = 'paired'
        elif action == 'back':
            self.page = None
        elif action == 'pcs:all':
            app.forget_paired()
        elif action[:3] == 'pc:':
            app.forget_one(action[3:])
        elif action == 'pair:cancel':
            app.cancel_pairing()
        elif action == 'client:drop':
            app.disconnect_client()

    def boot_on(self):
        try:
            return self.app.handlers.bootstart_state()['enabled']
        except Exception:
            return 1

    # ------------------------------------------------------------ drawing
    def draw(self, c, w, h):
        p = Painter(c, self.face, self.gfx, self.paint_cache)
        u = min(w, h) / 240.0
        self.u = u
        self.hits = []
        self.order = []
        head = int(28 * u)
        tabs = int(36 * u)
        top, bottom = head, h - tabs
        self.area = (top, bottom)
        c.clear(BG)
        v = self.view()
        content = v
        if v == 'sheet':
            content = self.page or self.tab
        s = self.scroll.get(content, 0)
        if content == 0:
            end = self.draw_status(p, w, top - s, u, top, bottom)
        elif content == 1:
            end = self.draw_activity(p, w, top - s, u)
        elif content == 2:
            end = self.draw_settings(p, w, top - s, u)
        else:
            end = self.draw_paired(p, w, top - s, u)
        self.max_scroll[content] = max(0, end + s - bottom)
        # header and tab bar over the scrolled content
        p.rect(0, 0, w, head, fill=BG)
        self.draw_header(p, w, head, u)
        p.rect(0, bottom, w, h, fill=BG)
        self.draw_tabs(p, w, bottom, h, u)
        if v == 'sheet':
            self.order = []
            self.draw_sheet(p, w, h, u)
        if self.order:
            i = min(self.focus.get(v, 0), len(self.order) - 1)
            self.focus[v] = i
            box = self.order[i][1]
            if self.touch_mode:
                pass
            elif v == 'sheet' or (box[3] > top and box[1] < bottom):
                p.rect(box[0] - 2, box[1] - 2, box[2] + 2, box[3] + 2,
                       outline=FOCUS, width=max(2, int(2 * u)))

    def hit(self, box, action, focusable=1):
        self.hits.append((box[0], box[1], box[2], box[3], action))
        if focusable:
            self.order.append((action, box))

    def draw_header(self, p, w, head, u):
        pad = int(8 * u)
        app = self.app
        if self.page == 'paired' and not app.pair_code:
            p.text(pad, int(6 * u), u'<  Paired PCs', FG, int(15 * u))
            self.hit((0, 0, int(w * 0.6), head), 'back', 0)
        else:
            p.text(pad, int(6 * u), u'SymbioLink', FG, int(15 * u), 1)
            x = pad + p.width(u'SymbioLink', int(15 * u), 1) + int(6 * u)
            p.text(x, int(9 * u), app.version_text(), SUB, int(11 * u))
        if app.sock is not None:
            label, color = u'Running', ACC
        else:
            label, color = u'Starting', AMBER
        tw = p.width(label, int(11 * u))
        p.text(w - pad - tw, int(9 * u), label, color, int(11 * u))
        p.disc(w - pad - tw - int(7 * u), int(15 * u), int(3 * u), color)
        p.rect(0, head - 1, w, head - 1, fill=LINE)

    def draw_tabs(self, p, w, y, h, u):
        p.rect(0, y, w, y, fill=LINE)
        cw = w / float(len(TABS))
        for i in range(len(TABS)):
            x1 = int(i * cw)
            x2 = int((i + 1) * cw)
            on = (i == self.tab and not self.page)
            color = SUB
            if on:
                color = ACC
                p.rrect(x1 + int(cw * 0.25), y + 1, x2 - int(cw * 0.25), y + int(4 * u),
                        int(1.5 * u), ACC)
            size = int(12 * u)
            tw = p.width(TABS[i], size)
            p.text(x1 + (x2 - x1 - tw) / 2, y + (h - y - size) / 2, TABS[i], color, size)
            self.hit((x1, y, x2, h), 'tab:%d' % i, 0)

    # -------------------------------------------------------------- status
    def state(self):
        app = self.app
        if app.pair_code:
            name = u'a PC'
            try:
                name = app.auth.pairing['name'].decode('utf-8', 'replace')
            except Exception:
                pass
            return u'Pairing', AMBER, u'with %s' % name
        cl = self.client()
        if cl is not None:
            return u'Connected', ACC, u'%s over %s' % (cl[0], cl[1])
        return u'Waiting', GREY, u'for a PC on port %d' % app.port

    def draw_status(self, p, w, y, u, top, bottom):
        """0.7.5: the state on one line, then what the person needs next:
        the address and command to type on the PC while waiting, what the
        PC is doing while connected; then the three ways in as switches."""
        pad = int(8 * u)
        app = self.app
        compact = (bottom - top) < 300 * u
        label, color, sub = self.state()
        y = y + pad
        # state row: light, label, who / where
        r = int(13 * u)
        cx, cy = pad + r + int(2 * u), y + r + int(2 * u)
        p.disc(cx, cy, r + int(5 * u), scale(color, 0.16))
        p.disc(cx, cy, r, color)
        p.disc(cx, cy, int(r * 0.38), scale(color, 0.45))
        tx = cx + r + int(12 * u)
        tw = w - tx - pad
        p.text(tx, y, p.fit(label, int(17 * u), tw, 1), FG, int(17 * u), 1)
        p.text(tx, y + int(21 * u), p.fit(sub, int(12 * u), tw), SUB, int(12 * u))
        y = y + max(2 * r + int(8 * u), int(38 * u)) + pad
        if app.status and not compact:
            p.text(pad, y, p.fit(app.status, int(10 * u), w - 2 * pad), AMBER, int(10 * u))
            y = y + int(16 * u)
        cl = self.client()
        if cl is None and not app.pair_code:
            y = self.draw_connect_card(p, w, y, u)
        elif cl is not None:
            y = self.draw_doing_card(p, w, y, u)
        # ways in: switches (tap or Select toggles)
        y = self.section(p, y, u, u'CONNECTIONS')
        usb = getattr(app.platform, 'usb_state', None) or ('off', '')
        usb_ok = usb[0] == 'ok'
        bt_on = app.bt_enabled() and 1 or 0
        ip = self.ip()
        if app.announce_on:
            wsub = u'visible to PCs'
        else:
            wsub = u'hidden, connect by address'
        if ip and app.announce_on:
            wsub = u'%s, visible' % ip
        elif ip:
            wsub = u'%s, hidden' % ip
        y = self.row(p, w, y, u, 'chip:wifi', u'Wi-Fi', wsub, app.announce_on and 1 or 0)
        if usb_ok:
            usub = u'ready, pick PC Suite mode'
        else:
            usub = u'off, tap to start'
        y = self.row(p, w, y, u, 'chip:usb', u'USB cable', usub, usb_ok and 1 or 0)
        if bt_on:
            bsub = app.bt_channel and u'on, channel %s' % app.bt_channel or u'on'
        else:
            bsub = u'off'
        y = self.row(p, w, y, u, 'chip:bt', u'Bluetooth', bsub, bt_on)
        if cl is not None:
            bh = int(34 * u)
            y = y + pad
            p.rframe(pad, y, w - pad, y + bh, int(8 * u), LINE, BG, max(1, int(u)))
            t = u'Disconnect %s' % cl[0]
            t = p.fit(t, int(13 * u), w - 4 * pad)
            p.text((w - p.width(t, int(13 * u))) / 2, y + (bh - int(13 * u)) / 2, t, FG, int(13 * u))
            self.hit((pad, y, w - pad, y + bh), 'client:drop')
            y = y + bh
        y = y + pad
        foot = u'Port %d. %d paired PCs. rx %s, tx %s' % (
            app.port, len(app.auth.keys), fmt_bytes(app.rx), fmt_bytes(app.tx))
        p.text(pad, y, p.fit(foot, int(10 * u), w - 2 * pad), SUB, int(10 * u))
        return y + int(16 * u) + pad

    def draw_connect_card(self, p, w, y, u):
        """While waiting: the address and the exact command for the PC."""
        pad = int(8 * u)
        ip = self.ip()
        x1, x2 = pad, w - pad
        ch = int(78 * u)
        p.rrect(x1, y, x2, y + ch, int(10 * u), CARD)
        p.text(x1 + pad, y + int(6 * u), u'CONNECT FROM THE PC', SUB, int(10 * u))
        if ip:
            p.text(x1 + pad, y + int(20 * u), p.fit(ip, int(22 * u), x2 - x1 - 2 * pad, 1),
                   FG, int(22 * u), 1)
            cmd = u'symcast %s' % ip
        else:
            p.text(x1 + pad, y + int(24 * u), u'Wi-Fi not connected', FG, int(15 * u))
            cmd = u'symcast --usb'
        p.text(x1 + pad, y + int(47 * u), p.fit(cmd, int(11 * u), x2 - x1 - 2 * pad), ACC, int(11 * u))
        other = u'or by cable: symcast --usb'
        if not ip:
            other = u'with the cable in, PC Suite mode'
        p.text(x1 + pad, y + int(62 * u), p.fit(other, int(10 * u), x2 - x1 - 2 * pad), SUB, int(10 * u))
        return y + ch + pad

    def draw_doing_card(self, p, w, y, u):
        """While connected: what the PC did last, in words."""
        pad = int(8 * u)
        x1, x2 = pad, w - pad
        rows = self.activity[:2]
        ch = int(22 * u) + len(rows) * int(30 * u)
        if not rows:
            ch = int(44 * u)
        p.rrect(x1, y, x2, y + ch, int(10 * u), CARD)
        p.text(x1 + pad, y + int(6 * u), u'THE PC IS DOING', SUB, int(10 * u))
        ty = y + int(22 * u)
        if not rows:
            p.text(x1 + pad, ty, u'Nothing yet', SUB, int(12 * u))
        for row in rows:
            t, words, detail, op, n = row
            if n > 1:
                words = u'%s (%d)' % (words, n)
            p.text(x1 + pad, ty, p.fit(words, int(13 * u), x2 - x1 - 2 * pad), FG, int(13 * u))
            small = t
            if detail:
                small = u'%s, %s' % (t, detail)
            p.text(x1 + pad, ty + int(15 * u), p.fit(small, int(10 * u), x2 - x1 - 2 * pad), SUB, int(10 * u))
            ty = ty + int(30 * u)
        return y + ch + pad

    # ------------------------------------------------------------ activity
    def draw_activity(self, p, w, y, u):
        pad = int(8 * u)
        y = y + int(4 * u)
        if not self.activity:
            p.text(pad, y + pad, u'No requests yet', SUB, int(12 * u))
            y = y + int(30 * u)
        for t, words, detail, op, n in self.activity:
            rh = int(32 * u)
            tw = p.width(t, int(10 * u))
            if n > 1:
                words = u'%s (%d)' % (words, n)
            p.text(pad, y + int(3 * u), p.fit(words, int(13 * u), w - 3 * pad - tw), FG, int(13 * u))
            p.text(w - pad - tw, y + int(5 * u), t, SUB, int(10 * u))
            small = op
            if detail:
                small = u'%s  %s' % (op, detail)
            p.text(pad, y + int(18 * u), p.fit(small, int(10 * u), w - 2 * pad), SUB, int(10 * u))
            p.rect(pad, y + rh - 1, w - pad, y + rh - 1, fill=LINE)
            y = y + rh
        y = y + int(6 * u)
        p.text(pad, y, u'LOG', SUB, int(10 * u))
        y = y + int(16 * u)
        for line in self.app.lines:
            p.text(pad, y, p.fit(line, int(10 * u), w - 2 * pad), 0xA0A0A0, int(10 * u))
            y = y + int(13 * u)
        return y + pad

    # ------------------------------------------------------------ settings
    def toggle(self, p, x2, cy, on, u):
        tw, th = int(30 * u), int(16 * u)
        x1 = x2 - tw
        fill = OFF
        if on:
            fill = ACC
        p.rrect(x1, cy - th / 2, x2, cy + th / 2, th / 2, fill)
        kx = x1 + th / 2
        if on:
            kx = x2 - th / 2
        p.disc(kx, cy, int(th * 0.38), FG)

    def row(self, p, w, y, u, action, title, sub, right):
        """right: 1/0 = a switch, a string = value + '>'."""
        pad = int(8 * u)
        rh = int(36 * u)
        tsize, ssize = int(13 * u), int(10 * u)
        if sub:
            p.text(pad, y + int(4 * u), title, FG, tsize)
            p.text(pad, y + int(20 * u), p.fit(sub, ssize, w * 0.6), SUB, ssize)
        else:
            p.text(pad, y + (rh - tsize) / 2, title, FG, tsize)
        if not isinstance(right, type(u'')) and not isinstance(right, type('')):
            self.toggle(p, w - pad, y + rh / 2, right, u)
        else:
            t = u'%s  >' % right
            p.text(w - pad - p.width(t, ssize), y + (rh - ssize) / 2, t, SUB, ssize)
        p.rect(pad, y + rh - 1, w - pad, y + rh - 1, fill=LINE)
        self.hit((0, y, w, y + rh - 2), action)
        return y + rh

    def section(self, p, y, u, title):
        p.text(int(8 * u), y + int(6 * u), title, SUB, int(10 * u))
        return y + int(20 * u)

    def draw_settings(self, p, w, y, u):
        app = self.app
        bt = app.bt_enabled() and 1 or 0
        y = self.section(p, y, u, u'CONNECTIONS')
        y = self.row(p, w, y, u, 'set:announce', u'Wi-Fi announce',
                     u'PCs on the Wi-Fi find this phone', app.announce_on and 1 or 0)
        y = self.row(p, w, y, u, 'set:bt', u'Bluetooth',
                     bt and (app.bt_channel and u'channel %s' % app.bt_channel or u'on')
                     or u'off', bt)
        y = self.row(p, w, y, u, 'set:wifi', u'Wi-Fi network', u'', u'choose')
        y = self.row(p, w, y, u, 'set:port', u'Port', u'used after a restart', u'%d' % app.port)
        y = self.row(p, w, y, u, 'set:usb', u'USB relay', u'', u'restart')
        y = self.section(p, y, u, u'PHONE')
        y = self.row(p, w, y, u, 'set:boot', u'Start at boot', u'', self.boot_on() and 1 or 0)
        y = self.row(p, w, y, u, 'set:paired', u'Paired PCs', u'', u'%d' % len(app.auth.keys))
        return y + int(8 * u)

    def draw_paired(self, p, w, y, u):
        pad = int(8 * u)
        pcs = []
        try:
            pcs = self.app.auth.paired()
        except Exception:
            pcs = []
        y = y + int(4 * u)
        if not pcs:
            p.text(pad, y + pad, u'No paired PCs', SUB, int(12 * u))
            y = y + int(30 * u)
        for pc_id, name in pcs:
            rh = int(44 * u)
            try:
                name = name.decode('utf-8', 'replace')
            except Exception:
                pass
            bw = int(40 * u)
            p.text(pad, y + int(6 * u), p.fit(name, int(13 * u), w - 3 * pad - bw), FG, int(13 * u))
            p.text(pad, y + int(24 * u), u'id %s' % pc_id[:12], SUB, int(10 * u))
            bx = w - pad - bw
            p.rframe(bx, y + int(4 * u), w - pad, y + rh - int(4 * u), int(8 * u), LINE, BG,
                     max(1, int(u)))
            p.text(bx + (bw - p.width(u'x', int(16 * u))) / 2, y + int(12 * u), u'x', RED, int(16 * u))
            self.hit((bx, y + int(4 * u), w - pad, y + rh - int(4 * u)), 'pc:%s' % pc_id)
            p.rect(pad, y + rh - 1, w - pad, y + rh - 1, fill=LINE)
            y = y + rh
        y = y + pad
        for t in (u'A PC paired once connects again', u'without a code. USB is trusted.'):
            p.text(pad, y, t, SUB, int(10 * u))
            y = y + int(13 * u)
        y = y + pad
        if pcs:
            bh = int(36 * u)
            p.rframe(pad, y, w - pad, y + bh, int(8 * u), LINE, BG, max(1, int(u)))
            t = u'Forget all'
            p.text((w - p.width(t, int(13 * u))) / 2, y + (bh - int(13 * u)) / 2, t, RED, int(13 * u))
            self.hit((pad, y, w - pad, y + bh), 'pcs:all')
            y = y + bh
        return y + pad

    # -------------------------------------------------------- pairing sheet
    def draw_sheet(self, p, w, h, u):
        pad = int(12 * u)
        code = u'%s' % self.app.pair_code
        digits = code.replace(u' ', u'')
        sh = int(190 * u)
        if sh > h - int(20 * u):
            sh = h - int(20 * u)
        y = h - sh
        # everything behind the sheet is inactive
        self.hits = []
        p.rrect(0, y, w, h + int(16 * u), int(16 * u), CARD)
        p.rrect(w / 2 - int(18 * u), y + int(6 * u), w / 2 + int(18 * u), y + int(10 * u),
                int(2 * u), OFF)
        y = y + int(16 * u)
        name = self.state()[2][5:]
        p.text(pad, y, p.fit(u'Pair with %s?' % name, int(16 * u), w - 2 * pad, 1), FG,
               int(16 * u), 1)
        y = y + int(22 * u)
        p.text(pad, y, u'Type this code on the PC', SUB, int(11 * u))
        y = y + int(20 * u)
        n = max(1, len(digits))
        gap = int(5 * u)
        bw = min((w - 2 * pad - (n - 1) * gap) / n, int(40 * u))
        bh = int(bw * 1.4)
        x = (w - (n * bw + (n - 1) * gap)) / 2
        size = int(bh * 0.6)
        for ch in digits:
            p.rrect(x, y, x + bw, y + bh, int(6 * u), BG)
            p.text(x + (bw - p.width(ch, size, 1)) / 2, y + (bh - size) / 2, ch, AMBER, size, 1)
            x = x + bw + gap
        y = y + bh + int(14 * u)
        bh2 = int(34 * u)
        p.rframe(pad, y, w - pad, y + bh2, int(8 * u), SUB, CARD, max(1, int(u)))
        t = u'Cancel'
        p.text((w - p.width(t, int(13 * u))) / 2, y + (bh2 - int(13 * u)) / 2, t, FG, int(13 * u))
        self.hit((pad, y, w - pad, y + bh2), 'pair:cancel')
