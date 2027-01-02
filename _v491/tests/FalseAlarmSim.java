package il.co.shomerapp;

import java.util.*;
import java.util.function.*;

/**
 * Motion models for tests/false-alarm.test.js: what a phone's accelerometer reads in ordinary moments and in real
 * shakes, run through the shipping PowerShake / StrokeShake / ShakeReveal / WakeRule classes.
 * Made-up physics, not recordings of people: it compares two versions of the rules, it does not predict how often
 * something happens in real life. (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
public class FalseAlarmSim {
  static final double G = 9.81; static final int HZ = 50, L = 7 * HZ;
  static Random r;
  static double u(double a, double b) { return a + (b - a) * r.nextDouble(); }
  static double t(int i) { return i / (double) HZ; }
  static double[] dir() { double[] v = { r.nextGaussian(), r.nextGaussian(), r.nextGaussian() }; return unit(v); }
  static double[] v(double x, double y, double z) { return new double[]{ x, y, z }; }
  static double n(double[] a) { return Math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]); }
  static double[] unit(double[] a) { double n = n(a); return v(a[0] / n, a[1] / n, a[2] / n); }
  static double[] cross(double[] a, double[] b) { return v(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); }
  static double[][] rot(double[] ax, double an) {
    double[] a = unit(ax); double c = Math.cos(an), s = Math.sin(an), k = 1 - c, x = a[0], y = a[1], z = a[2];
    return new double[][]{ { c + x * x * k, x * y * k - z * s, x * z * k + y * s }, { y * x * k + z * s, c + y * y * k, y * z * k - x * s }, { z * x * k - y * s, z * y * k + x * s, c + z * z * k } };
  }
  static double[][] mul(double[][] a, double[][] b) { double[][] o = new double[3][3]; for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) for (int k = 0; k < 3; k++) o[i][j] += a[i][k] * b[k][j]; return o; }
  static double[] ap(double[][] a, double[] x) { return v(a[0][0] * x[0] + a[0][1] * x[1] + a[0][2] * x[2], a[1][0] * x[0] + a[1][1] * x[1] + a[1][2] * x[2], a[2][0] * x[0] + a[2][1] * x[1] + a[2][2] * x[2]); }
  static double[] tr(double[][] a, double[] x) { return v(a[0][0] * x[0] + a[1][0] * x[1] + a[2][0] * x[2], a[0][1] * x[0] + a[1][1] * x[1] + a[2][1] * x[2], a[0][2] * x[0] + a[1][2] * x[1] + a[2][2] * x[2]); }

  /** A movement: world acceleration + orientation, sample by sample. */
  static class M {
    double[][] a = new double[L][3]; double[][][] R = new double[L][][];
    M() { double[][] R0 = rot(dir(), u(0, 3)); for (int i = 0; i < L; i++) R[i] = R0; }
    M reach(double t0, double dur, double dist, double[] d) {
      d = unit(d);
      for (int i = 0; i < L; i++) { double x = (t(i) - t0) / dur; if (x <= 0 || x >= 1) continue; double q = dist / (dur * dur) * (60 * x - 180 * x * x + 120 * x * x * x); for (int k = 0; k < 3; k++) a[i][k] += q * d[k]; }
      return this;
    }
    M turn(double t0, double dur, double[] ax, double an) {
      for (int i = 0; i < L; i++) { double x = Math.max(0, Math.min(1, (t(i) - t0) / dur)); R[i] = mul(rot(ax, an * x * x * x * (10 - 15 * x + 6 * x * x)), R[i]); }
      return this;
    }
    M steps(double f, double s, double swing) {
      double ph = u(0, 1 / f), q = u(0, 6);
      for (int k = 0; k <= 9 * f; k++) { double c = k / f + ph, m = u(.8, 1.2); for (int i = 0; i < L; i++) a[i][2] += s * G * m * Math.exp(-Math.pow((t(i) - c) / .028, 2)); }
      for (int i = 0; i < L; i++) { a[i][0] += swing * G * Math.sin(Math.PI * f * t(i) + q); a[i][2] -= .12 * s * G * Math.sin(2 * Math.PI * f * t(i)); }
      return this;
    }
    M knock(double t0, double g, double ms) { for (int i = 0; i < L; i++) if (t(i) >= t0 && t(i) < t0 + ms / 1000) a[i][2] += g * G; return this; }
    double[][] out() { double[][] o = new double[L][]; for (int i = 0; i < L; i++) o[i] = tr(R[i], v(a[i][0], a[i][1], a[i][2] + G)); return o; }
  }
  static M armDown() { double t0 = u(-.35, -.05), d = u(.3, .8); return new M().reach(t0, d, u(.35, .7), v(u(-.4, .4), u(-.4, .4), -1)).turn(t0, d, dir(), u(1, 2.6)); }

  /** A rigid phone tossed or dropped: eight corners on a surface that is soft (small k) or hard (big k). */
  static double[][] toss(boolean soft) {
    double t0 = u(.5, 3.5); double[][] o = armDown().out(); int n0 = (int) (t0 * HZ);
    double[] td = dir(); double tq = u(3, 9); int m = (int) (.25 * HZ);
    for (int i = Math.max(0, n0 - m); i < n0; i++) for (int k = 0; k < 3; k++) o[i][k] += tq * td[k] * Math.sin(Math.PI * (i - n0 + m) / m);
    double mass = .19, dt = 1e-4; double[] dim = { .075, .16, .008 }, I = { mass / 12 * (dim[1] * dim[1] + dim[2] * dim[2]), mass / 12 * (dim[0] * dim[0] + dim[2] * dim[2]), mass / 12 * (dim[0] * dim[0] + dim[1] * dim[1]) };
    double k = (soft ? u(250, 900) : u(8e3, 3e4)) / 4, c = (soft ? u(1.5, 6) : u(8, 25)) / 4;
    double[] s = { u(-.02, .02), u(.02, .06), 0 }, p = { 0, 0, u(.15, .6) }, ve = { u(.3, 2), 0, u(0, .8) }, w = dir(); double w0 = u(1, 14); for (int i = 0; i < 3; i++) w[i] *= w0;
    double[][] R = rot(dir(), u(0, 3)); double[] buf = new double[3]; int per = (int) Math.round(1 / (HZ * dt)), at = n0;
    for (long i = 0; at < L; i++) {
      double[] F = new double[3], Tq = new double[3], ww = ap(R, w); boolean hit = false;
      for (int q = 0; q < 8; q++) {
        double[] pt = ap(R, v(((q & 1) * 2 - 1) * dim[0] / 2, ((q >> 1 & 1) * 2 - 1) * dim[1] / 2, ((q >> 2) * 2 - 1) * dim[2] / 2));
        double z = p[2] + pt[2]; if (z >= 0) continue; hit = true;
        double[] rv = cross(ww, pt); double vx = ve[0] + rv[0], vy = ve[1] + rv[1], vz = ve[2] + rv[2], fz = Math.max(0, -k * z - c * vz);
        double[] f = v(-.5 * fz * Math.tanh(vx / .05), -.5 * fz * Math.tanh(vy / .05), fz), tt = cross(pt, f); for (int j = 0; j < 3; j++) { F[j] += f[j]; Tq[j] += tt[j]; }
      }
      double[] tb = tr(R, Tq), Iw = v(I[0] * w[0], I[1] * w[1], I[2] * w[2]), gy = cross(w, Iw), al = new double[3];
      for (int j = 0; j < 3; j++) al[j] = (tb[j] - gy[j]) / I[j] - (hit ? 3 * w[j] : 0);
      double[] sb = tr(R, v(F[0] / mass, F[1] / mass, F[2] / mass)), e1 = cross(al, s), e2 = cross(w, cross(w, s));
      for (int j = 0; j < 3; j++) { buf[j] += sb[j] + e1[j] + e2[j]; ve[j] += (F[j] / mass - (j == 2 ? G : 0)) * dt; p[j] += ve[j] * dt; w[j] += al[j] * dt; }
      double an = n(w) * dt; if (an > 1e-12) R = mul(R, rot(w, an));
      if (i % 500 == 0) { double[] x = unit(v(R[0][0], R[1][0], R[2][0])), y = v(R[0][1], R[1][1], R[2][1]); double dd = x[0] * y[0] + x[1] * y[1] + x[2] * y[2]; y = unit(v(y[0] - dd * x[0], y[1] - dd * x[1], y[2] - dd * x[2])); double[] z = cross(x, y); R = new double[][]{ { x[0], y[0], z[0] }, { x[1], y[1], z[1] }, { x[2], y[2], z[2] } }; }
      if ((i + 1) % per == 0) { o[at++] = v(buf[0] / per, buf[1] / per, buf[2] / per); buf = new double[3]; }
    }
    return o;
  }

  static double[][] shake(double a0, double a1, double f0, double f1, boolean up) {
    M m = new M(); double t0 = u(.4, 2.2), dur = u(1.8, 3.2), amp = u(a0, a1), f = u(f0, f1), A = u(.1, .7), ph = 0, q = u(0, 6); double[] d = up ? unit(v(u(-.2, .2), u(-.2, .2), 1)) : dir(), ax = dir();
    for (int i = 0; i < L; i++) { if (t(i) < t0 || t(i) >= t0 + dur) continue; ph += 2 * Math.PI * f * (1 + .06 * r.nextGaussian()) / HZ; double g = amp * G * (1 + .15 * Math.sin(2 * Math.PI * .7 * t(i) + q)) * Math.sin(ph); for (int k = 0; k < 3; k++) m.a[i][k] += g * d[k]; m.R[i] = mul(m.R[i], rot(ax, A * Math.sin(ph))); }
    return m.out();
  }
  static double[][] fidget() { M m = new M(); int k = 2 + r.nextInt(4); for (int i = 0; i < k; i++) m.reach(u(0, 5), u(.25, .7), u(.03, .35), dir()); return m.turn(u(0, 3), u(.25, .8), dir(), u(.2, 2.2)).out(); }
  static double[][] pocket() { double t0 = u(0, .4); return new M().reach(t0, u(.35, .8), u(.4, .8), v(u(-.4, .4), u(-.4, .4), 1)).reach(t0 + u(.5, 1.5), u(.3, .6), u(.05, .3), dir()).turn(t0, u(.4, .9), dir(), u(1, 2.8)).out(); }

  static class K { String kind, wake, name; Supplier<double[][]> f; K(String k, String w, String n, Supplier<double[][]> f) { kind = k; wake = w; name = n; this.f = f; } }
  static final K[] KS = {
    new K("no", "call", "call ends, arm comes down", () -> armDown().out()),
    new K("no", "call", "call ends, phone put on a table", () -> { double t0 = u(.5, 3); return armDown().reach(t0, u(.4, .9), u(.3, .6), dir()).knock(t0 + 1, u(1, 4), 40).out(); }),
    new K("no", "call", "call ends, phone put on a bed", () -> { double t0 = u(.5, 3); return armDown().reach(t0, u(.4, .9), u(.3, .8), dir()).knock(t0 + 1, u(.5, 2.5), 80).out(); }),
    new K("no", "call", "call ends, phone tossed on a bed", () -> toss(true)),
    new K("no", "call", "call ends while walking", () -> armDown().steps(u(1.6, 2.2), u(.4, 1.1), u(0, .5)).out()),
    new K("no", "call", "call ends, talking with the hands", () -> { M m = armDown(); for (int i = 0; i < 5; i++) m.reach(.5 + i * u(.5, .9), u(.25, .5), u(.1, .4), dir()); return m.out(); }),
    new K("no", "press", "message lights the screen, phone taken from a pocket", () -> pocket()),
    new K("no", "press", "message lights the screen, phone tossed on a bed", () -> toss(true)),
    new K("no", "press", "message lights the screen while walking", () -> new M().steps(u(1.6, 2.2), u(.4, 1.1), u(0, .5)).out()),
    new K("no", "press", "message lights the screen while running", () -> new M().steps(u(2.4, 3.2), u(1.4, 3.2), u(0, .9)).out()),
    new K("no", "press", "pressed to see the time, then moved about", () -> fidget()),
    new K("no", "press", "pressed, then dropped on the floor", () -> toss(false)),
    new K("no", "press", "pressed, then talking with lively hands", () -> { M m = armDown(); for (int i = 0; i < 5; i++) m.reach(.5 + i * u(.5, .9), u(.25, .5), u(.1, .4), dir()); return m.out(); }),
    new K("no", "use", "phone already in use, moved about", () -> fidget()),
    new K("no", "use", "phone already in use, tossed on a bed", () -> toss(true)),
    new K("no", "press", "pressed, then hands that never stop moving", () -> { M m = armDown(); for (double q = .5; q < 7; q += u(.5, .9)) m.reach(q, u(.25, .5), u(.1, .4), dir()); return m.out(); }),
    new K("sos", "press", "locked phone: three firm shakes, then stop", () -> { M m = new M(); double t0 = u(.4, 1.6), amp = u(1.9, 2.8), f = u(1.6, 2.8), A = u(.1, .7), ph = 0; double[] d = dir(), ax = dir(); for (int i = 0; i < L; i++) { if (t(i) < t0 || ph >= 6 * Math.PI) continue; ph += 2 * Math.PI * f * (1 + .06 * r.nextGaussian()) / HZ; for (int k = 0; k < 3; k++) m.a[i][k] += amp * G * Math.sin(ph) * d[k]; m.R[i] = mul(m.R[i], rot(ax, A * Math.sin(ph))); } return m.out(); }),
    new K("sos", "press", "locked phone: hard shake", () -> shake(2.6, 4.5, 2.6, 4, false)),
    new K("sos", "press", "locked phone: firm shake", () -> shake(1.9, 2.8, 1.6, 2.8, false)),
    new K("sos", "press", "locked phone: up and down shake", () -> shake(2, 3.2, 1.8, 3.2, true)),
    new K("sos", "press", "locked phone: weak shake", () -> shake(1.3, 1.9, 1.6, 2.6, false)),
    new K("sos", "press", "locked phone: firm shake that goes on until the countdown", () -> { M m = new M(); double t0 = u(.4, 1.6), amp = u(1.9, 2.8), f = u(1.6, 2.8), A = u(.1, .7), ph = 0; double[] d = dir(), ax = dir(); for (int i = 0; i < L; i++) { if (t(i) < t0) continue; ph += 2 * Math.PI * f * (1 + .06 * r.nextGaussian()) / HZ; for (int k = 0; k < 3; k++) m.a[i][k] += amp * G * Math.sin(ph) * d[k]; m.R[i] = mul(m.R[i], rot(ax, A * Math.sin(ph))); } return m.out(); }),
    new K("sos", "callpress", "in a call, phone still near: press + hard shake", () -> shake(2.6, 4.5, 2.6, 4, false)),
    new K("sos", "noprox", "in a call, no proximity answer: press + firm shake", () -> shake(1.9, 2.8, 1.6, 2.8, false)),
    new K("sos", "late", "lock and wake at once, signals late: firm shake", () -> shake(1.9, 2.8, 1.6, 2.8, false)),
    new K("sos", "after", "call over, then lock, wake and firm shake", () -> shake(1.9, 2.8, 1.6, 2.8, false)),
    new K("sos", "slept", "phone slept at the ear, press + firm shake", () -> shake(1.9, 2.8, 1.6, 2.8, false)),
  };

  /** What the phone reports around the moment the screen comes on (time 0). Returns true when a window opens. */
  static int rule(boolean now, String wake, PowerShake ps) {
    WakeRule w = new WakeRule(); w.start(true); int res = PowerShake.NONE; final boolean ON = true, OFF = false;
    Object[][] e;   // time, what, value, awake
    switch (wake) {
      case "use": e = new Object[][]{}; break;
      case "call": e = new Object[][]{ { -60000, "d", OFF, true }, { -59950, "p", true }, { -250, "p", false }, { 0, "d", ON, true } }; break;
      case "callpress": e = new Object[][]{ { -60000, "d", OFF, true }, { -59950, "p", true }, { 0, "d", ON, true } }; break;
      case "noprox": e = new Object[][]{ { -60000, "d", OFF, true }, { 0, "d", ON, true } }; break;
      case "late": e = new Object[][]{ { -300, "d", OFF, true }, { -250, "p", false }, { 0, "d", ON, true }, { 60, "b", ON } }; break;
      case "after": e = new Object[][]{ { -30000, "d", OFF, true }, { -29950, "p", true }, { -5250, "p", false }, { -5000, "d", ON, true }, { -700, "d", OFF, false }, { -690, "b", OFF }, { 0, "d", ON, true }, { 40, "b", ON } }; break;
      case "slept": e = new Object[][]{ { -30000, "d", OFF, true }, { -29950, "p", true }, { -9000, "b", OFF }, { 0, "d", ON, true }, { 40, "b", ON } }; break;
      default: e = new Object[][]{ { -20000, "d", OFF, false }, { -19990, "b", OFF }, { 0, "d", ON, true }, { 40, "b", ON } };
    }
    Boolean last = true;
    for (Object[] x : e) {
      long tm = (Integer) x[0]; boolean val = (Boolean) x[2]; int c = WakeRule.NONE;
      if (now) { if (x[1].equals("d")) c = w.display(val, (Boolean) x[3]); else if (x[1].equals("b")) c = w.broadcast(val); else w.proximity(val); }
      else if (!x[1].equals("p") && last != val) { last = val; c = val ? WakeRule.PRESS_ON : WakeRule.PRESS_OFF; }   // build 260 and 209
      if (c == WakeRule.PRESS_ON) res = ps.press(tm, true); else if (c == WakeRule.PRESS_OFF) res = ps.press(tm, false);
    }
    return res;
  }

  /** args: which rules ("now" or "before" for the wake rule), traces per case, seed, a sensor range in g. Prints fires per case. */
  public static void main(String[] a) {
    boolean now = a[0].equals("now"); int N = Integer.parseInt(a[1]); long seed = Long.parseLong(a[2]); double range = a.length > 3 ? Double.parseDouble(a[3]) * G : 0;
    for (int k = 0; k < KS.length; k++) {
      int fire = 0; r = new Random(seed * 1000 + k);
      for (int i = 0; i < N; i++) {
        PowerShake ps = new PowerShake(); if (range > 0) ps.setStroke(1.5, range);
        double[][] o = KS[k].f.get(); rule(now, KS[k].wake, ps); boolean f = false;
        for (int j = 0; j < L && !f; j++) { double[] s = o[j]; for (int q = 0; q < 3; q++) { s[q] += .25 * r.nextGaussian(); if (range > 0) s[q] = Math.max(-range, Math.min(range, s[q])); } f = ps.sample(20L * j, s[0], s[1], s[2]) == PowerShake.FIRE; }
        if (f) fire++;
      }
      System.out.println(KS[k].kind + "|" + KS[k].name + "|" + fire + "|" + N);
    }
  }
}
