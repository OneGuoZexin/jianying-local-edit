"""Rebuild the four original demo assets. No downloads, fonts or source media.

Requires Python 3.11, numpy, opencv-python-headless and ffmpeg with libx264.
Use a new output directory to keep any existing project media untouched.
"""
import argparse
import math
from pathlib import Path
import subprocess
import wave

import cv2 as cv
import numpy as np


W, H, FPS, SECONDS, RATE = 1280, 720, 30, 6, 48000
HITS = (1, 3, 5)
Y, X = np.ogrid[0:H, 0:W]
X, Y = X.astype(np.float32), Y.astype(np.float32)
cv.setNumThreads(1)


def colour(*rgb):
    return np.array(rgb, dtype=np.float32)


def mix(a, b, f):
    return a + (b - a) * np.clip(f, 0, 1)[..., None]


def field(rng, rows, cols):
    grid = rng.standard_normal((rows, cols), dtype=np.float32)
    return cv.resize(grid, (W, H), interpolation=cv.INTER_CUBIC)


def dab(frame, x, y, radius, rgb, *, soft=False):
    """Draw an antialiased disc or add a Gaussian pool of light."""
    extent = radius * (3 if soft else 1) + 1
    left, right = max(0, int(x - extent)), min(W, math.ceil(x + extent))
    top, bottom = max(0, int(y - extent)), min(H, math.ceil(y + extent))
    if left >= right or top >= bottom:
        return
    patch = frame[top:bottom, left:right]
    d2 = (X[:, left:right] - x) ** 2 + (Y[top:bottom] - y) ** 2
    if soft:
        patch += np.exp(-d2 / (2 * radius**2))[..., None] * rgb
    else:
        patch[:] = mix(patch, rgb, radius + .5 - np.sqrt(d2))


def pixels(frame):
    return np.clip(frame + .5, 0, 255).astype(np.uint8)


class Orbit:
    """An orthographically projected, tilted ring system."""
    cx, cy, size = 640, 304, 158

    def __init__(self):
        self.ca, self.sa = math.cos(-.26), math.sin(-.26)
        rng = np.random.default_rng(2027)
        u = self.ca * (X - self.cx) + self.sa * (Y - self.cy)
        v = self.ca * (Y - self.cy) - self.sa * (X - self.cx)
        r = np.hypot(u, v)
        ring = np.hypot(u, v * 3.65)
        halo = np.exp(-np.maximum(0, r - self.size) / 125)
        dust = sum(field(rng, 3 * 2**k, 7 * 2**k) * .63**k for k in range(7))
        density = np.exp(-((v + 120 + .19 * u + 14 * dust) / 115) ** 2)
        sky = colour(5, 10, 26) + halo[..., None] * colour(10, 53, 76)
        sky += (density * (1 + .43 * dust))[..., None] * colour(12, 14, 23)
        for _ in range(900):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            size = rng.uniform(.32, 1.1)
            tint = colour(150, 199, 255) * rng.uniform(.18, .87)
            dab(sky, x, y, size, tint)
            if size > 1:
                dab(sky, x, y, 2.5, tint * .2, soft=True)

        # Fine ice bands and thin guide orbits. Hide the rear arc behind the globe.
        layers = .45 + .10 * np.sin(.72 * ring) + .06 * np.sin(3.2 * ring)
        layers += .23 * np.cos(.145 * ring)
        layers *= ((ring > 216) & (ring < 286)) | ((ring > 293) & (ring < 314))
        layers *= np.minimum(1, np.abs(ring - 216) / 25)
        for radius, strength in [(201, .36), (289, .5), (320, .39), (367, .95), (393, .25)]:
            layers += strength * np.exp(-((ring - radius) / 2.3) ** 2)
        layers *= np.where((v < 0) & (r < self.size), 0, 1)
        self.rings = mix(colour(64, 175, 218), colour(195, 242, 255), .55 - u / 550)
        self.rings *= layers[..., None]
        self.bg = sky * np.clip((675 - Y) / 188, .24, 1)[..., None]
        self.patch = np.s_[self.cy-163:self.cy+164, self.cx-163:self.cx+164]
        self.r = r[self.patch] / self.size
        self.u, self.v = u[self.patch] / self.size, v[self.patch] / self.size
        self.z = np.sqrt(np.maximum(0, 1 - self.r**2))
        self.noise = sum(field(rng, 20 * 2**k, 6 * 2**k) * .58**k for k in range(6))
        self.depth = np.arctan2(self.u, self.z)
        self.latitude = np.arcsin(np.clip(self.v * .96 - self.z * .28, -1, 1))
        self.light = np.maximum(0, -.64 * self.u - .73 * self.v + .24 * self.z)
        self.limb = np.exp(-np.abs(self.r - .99) * 36)
        self.ticks = rng.uniform(0, 2 * math.pi, 17)

    def at(self, angle):
        a, b = 367 * math.cos(angle), 367 * math.sin(angle) / 3.65
        return self.cx + self.ca * a - self.sa * b, self.cy + self.sa * a + self.ca * b

    def frame(self, t):
        sky = self.bg.copy()
        noise = cv.remap(self.noise, (self.depth + 2 + t * .13) * 240,
                         360 + self.latitude * 210, cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP)
        band = self.latitude * 32 + .86 * noise
        stripes = .56 + noise * .14 + np.cos(band) * .15 + .10 * np.sin(band * 2)
        planet = mix(colour(10, 88, 150), colour(153, 248, 241), stripes)
        planet *= (.06 + .92 * self.light[..., None] ** .72)
        planet += colour(6, 11, 24) + (1 - self.z[..., None])**3 * colour(18, 68, 87)
        planet += self.limb[..., None] * (.25 + self.light[..., None]) * colour(89, 158, 189)
        sky[self.patch] = mix(sky[self.patch], planet, (1 - self.r) * self.size + .5)
        sky += self.rings
        angle = math.pi * (1 - t) / 2
        for gate in (0, math.pi):
            x, y = self.at(gate)
            d = np.abs(X - x) + np.abs(Y - y)
            sky += np.exp(-((d - 24) / 1.3)**2)[..., None] * colour(143, 122, 83)
        for hit in HITS:
            dt = t - hit
            if 0 <= dt < .85:
                x, y = self.at(math.pi * (hit - 1) / 2)
                fade = (1 - dt / .85)**2
                radius = 22 + 155 * (1 - math.exp(-3 * dt))
                dab(sky, x, y, 49, colour(212, 107, 21) * math.exp(-7 * dt), soft=True)
                ring = np.hypot(X - x, Y - y) - radius
                sky += np.exp(-(ring / 2)**2)[..., None] * colour(241, 174, 88) * fade
                for i, theta in enumerate(self.ticks):
                    dist = 19 + dt * (96 + 13 * i)
                    dab(sky, x + dist * math.cos(theta), y + dist * math.sin(theta),
                        .65 + fade, colour(255, 185, 81) * fade, soft=True)
        # A short luminous trail follows the moving object. The far arc
        # passes behind the planet around 2 s.
        far = math.sin(angle) < 0
        if far:
            foreground = sky[self.patch].copy()
        for i in range(90, 0, -1):
            x, y = self.at(angle + i * .005)
            dab(sky, x, y, 1.7 + 2.1 * (1 - i / 90),
                colour(22, 10, 3) * (1 - i / 90), soft=True)
        x, y = self.at(angle)
        for size, tint in [(33, (88, 38, 3)), (15, (181, 65, 6))]:
            dab(sky, x, y, size, colour(*tint), soft=True)
        dab(sky, x, y, 12, colour(255, 162, 54))
        dab(sky, x - 1, y - 1, 9, colour(255, 245, 176))
        if far:
            sky[self.patch] = mix(sky[self.patch], foreground, (1 - self.r) * self.size + .5)
        return pixels(sky)


class Tide:
    """Sunset, mountains, water, three falling glass droplets."""
    sea = 263
    impacts = [(572, 392), (768, 420), (572, 392)]

    def __init__(self):
        rng = np.random.default_rng(41)
        y = Y[:self.sea]
        sky = mix(colour(62, 51, 100), colour(248, 115, 110), (y + 38) / 229)
        sky = mix(sky, colour(255, 189, 123), (y - 155) / 108) + np.zeros((1, W, 1), np.float32)
        distance = np.hypot(X - 830, y - 162)
        sky += np.exp(-distance[..., None] / 130) * colour(121, 120, 51)
        sky = mix(sky, colour(255, 244, 183), 85 - distance)
        haze = field(rng, 136, 7)[:self.sea]
        sky += np.maximum(0, haze - .9)[..., None] * colour(13, 9, 8)
        for i, tint in enumerate([(204, 102, 112), (134, 75, 113), (73, 55, 98), (36, 36, 74)]):
            # Successive ridges frame the sun, with a lower valley by the water.
            offset = 540 + i * 100
            height = (np.abs(X - offset) / 830)**1.4 * 120 + (3 - i) * 12
            for scale in range(5):
                noise = rng.standard_normal((1, 8 * 3**scale), dtype=np.float32)
                height += cv.resize(noise, (W, 1), interpolation=cv.INTER_CUBIC) * 15 / 2.25**scale
            sky = mix(sky, colour(*tint), y + height - self.sea)
        self.sky = sky
        self.y = Y[self.sea:] - self.sea
        self.light = np.exp(-((X - 830) / (63 + .45 * self.y))**2)
        self.water = mix(colour(217, 111, 115), colour(58, 52, 104), self.y / 174)
        self.water = mix(self.water, colour(10, 19, 51), (self.y - 75) / 300)
        self.water = self.water + self.light[..., None] * colour(38, 19, 8)
        self.displace = field(rng, 300, 23)
        self.uv = (X / (.24 + self.y / 415) + 5.4 * self.y) * .28
        self.grid = (self.y + 36)**.66 * 18 + .3 * np.sin(X / 45)
        self.drops = rng.uniform(.2, 1, (17, 3))

    def frame(self, t):
        rough = cv.remap(self.displace, self.uv + t * 18, self.grid - t * 4,
                         cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP)
        rough += .4 * np.sin(.11 * self.uv + .7 * self.grid + t * 2)
        sea = self.water + rough[..., None] * colour(6, 6, 9)
        gloss = self.light * np.maximum(0, rough + 1 - self.y / 90)
        sea += gloss[..., None] * colour(123, 81, 42)
        frame = np.concatenate([self.sky, sea])
        for hit, (x, y) in zip(HITS, self.impacts):
            dt = t - hit
            if -.85 <= dt < 0:
                rad = min(22, (dt + .85) * 140)
                fy = y - 22 - (y - 62) * (1 - (1 + dt / .85)**2)
                self.glass(frame, x, fy, rad)
                dab(frame, x, y, 19, colour(110, 52, 38) * math.exp(7 * dt), soft=True)
            if 0 <= dt < 1.9:
                # Concentric ripples foreshorten towards the far bank.
                dy = self.y - (y - self.sea)
                dist = np.hypot(X - x, dy * 4.35) + 1.4 * rough
                speed = 280 * dt / (1 + .24 * dt)
                fade = (1 - dt / 1.9)**1.4
                for i in range(3):
                    d = dist - (19 + speed) * (1 - .17 * i)
                    ring = np.exp(-(d / (3.7 + dt))**2) - .43 * np.exp(-((d + 9) / 7)**2)
                    frame[self.sea:] += ring[..., None] * colour(255, 194, 143) * fade / (1 + .7 * i)
                dab(frame, x, y, 43, colour(240, 144, 92) * math.exp(-10 * dt), soft=True)
                if dt < .58:
                    for i, (a, b, c) in enumerate(self.drops):
                        rise = 535 * a * dt - 946 * dt**2
                        if rise > 0:
                            px = x + math.copysign(192 * b * dt, (i % 2) - .5)
                            self.glass(frame, px, y - rise, 1 + 3.5 * c)
                if dt < .33:
                    dab(frame, x, y - 4, 14 - 35 * dt, colour(255, 247, 220))
        return pixels(frame)

    @staticmethod
    def glass(frame, x, y, radius):
        if radius <= 0:
            return
        dab(frame, x, y, radius, colour(255, 221, 170))
        dab(frame, x, y - radius * .035, radius * .90, colour(88, 60, 100))
        dab(frame, x - radius * .18, y + radius * .46, .31 * radius, colour(239, 135, 105))
        dab(frame, x + radius * .32, y - radius * .48, .23 * radius, colour(255, 248, 232))
        dab(frame, x + radius * .26, y - radius * .46, radius * .9, colour(97, 69, 45), soft=True)


def sound(path, water):
    """Single transient per contact, silent elsewhere. No recordings or music."""
    rng = np.random.default_rng(314)
    t = np.arange(int(.72 * RATE)) / RATE
    samples = np.zeros(RATE * SECONDS)
    for hit in HITS:
        noise = rng.standard_normal(len(t))
        if water:
            # Bubble resonance sweeps up; spray trails the initial plop.
            phase = 2 * math.pi * (470 * t + 4100 * t**2)
            event = np.sin(phase) * np.exp(-t * 29)
            event += .34 * np.convolve(noise, np.ones(9) / 9, mode="same") * np.exp(-t * 13)
        else:
            # A low, descending electrical transient and a soft switch click.
            phase = 2 * math.pi * (104 * t + 3.1 * (1 - np.exp(-130 * t)))
            event = np.sin(phase) * np.exp(-t * 14) + .1 * noise * np.exp(-t * 125)
        event *= (1 - np.exp(-t * 1300)) * np.clip((.72 - t) / .04, 0, 1)
        samples[hit * RATE:hit * RATE + len(t)] = event
    pcm = np.rint(samples * (10000 / np.abs(samples).max())).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, RATE, len(pcm), "NONE", "NONE"))
        out.writeframes(pcm.tobytes())


def video(path, scene):
    command = [
        "ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0", "-map_metadata", "-1", "-an",
        "-vf", "scale=out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264",
        "-threads", "4", "-crf", "17", "-preset", "medium", "-g", "30", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(path)
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for n in range(SECONDS * FPS):
            encoder.stdin.write(scene.frame(n / FPS).tobytes())
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, command)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    sound(args.out / "pulse.wav", water=False)
    sound(args.out / "drop.wav", water=True)
    video(args.out / "orbit.mp4", Orbit())
    video(args.out / "tide.mp4", Tide())


if __name__ == "__main__":
    main()
