package il.co.ttsprobe;
import android.app.Activity; import android.os.*; import android.speech.tts.*; import android.util.Log;
import java.io.File; import java.util.*;
/* Test only: speaks SHOMER's countdown lines into files with the phone's own voices. (c) 2026 3Shamrocks Studio (Dave Markovich). */
public class M extends Activity {
  TextToSpeech t; final List<String[]> q = new ArrayList<>(); int i = -1; final Handler h = new Handler(Looper.getMainLooper()); int tries = 0;
  static void l(String s) { Log.i("TTSPROBE", s); }
  protected void onCreate(Bundle b) { super.onCreate(b);
    q.add(new String[]{"en_a","en","SHOMER alarm. Sending SOS in 10 seconds. Tap Cancel to stop."});
    q.add(new String[]{"en_b","en","SHOMER alarm activated. Sending SOS in 10 seconds. Tap Cancel to stop."});
    q.add(new String[]{"he_a","iw","אזעקת שומר. שולחים SOS בעוד 10 שניות. לחצו ביטול כדי לעצור."});
    q.add(new String[]{"he_b","iw","אזעקת שומר הופעלה. שולחים SOS בעוד 10 שניות. לחצו ביטול כדי לעצור."});
    q.add(new String[]{"ar_a","ar","إنذار شومر. إرسال SOS خلال 10 ثوانٍ. اضغطوا إلغاء للإيقاف."});
    q.add(new String[]{"ar_b","ar","تم تفعيل إنذار شومر. إرسال SOS خلال 10 ثوانٍ. اضغطوا إلغاء للإيقاف."});
    t = new TextToSpeech(this, st -> { l("init " + st + " engine " + t.getDefaultEngine());
      for (Voice v : t.getVoices()) { String g = v.getLocale().getLanguage(); if (g.equals("iw")||g.equals("he")||g.equals("ar")||v.getLocale().toString().equals("en_US")) l("voice " + v.getName() + " q" + v.getQuality() + " net " + v.isNetworkConnectionRequired() + " " + v.getFeatures()); }
      t.setOnUtteranceProgressListener(new UtteranceProgressListener() { public void onStart(String s) {}
        public void onDone(String s) { l("ok " + s); h.post(M.this::next); }
        public void onError(String s) { l("error " + s); h.postDelayed(M.this::again, 6000); } });
      next(); }); }
  void next() { i++; tries = 0; run(); }
  void again() { if (++tries > 12) { l("gave up " + q.get(i)[0]); next(); } else run(); }
  void run() { if (i >= q.size()) { l("ALLDONE"); return; } String[] a = q.get(i);
    int ok = t.setLanguage(a[1].equals("en") ? Locale.US : a[1].equals("iw") ? new Locale("iw","IL") : new Locale("ar"));
    if (tries == 0 || tries % 4 == 0) l("lang " + a[0] + " " + ok + " voice " + (t.getVoice() == null ? "none" : t.getVoice().getName()));
    if (ok < 0) { h.postDelayed(this::again, 6000); return; }
    t.setSpeechRate(0.95f); t.synthesizeToFile(a[2], null, new File(getExternalFilesDir(null), a[0] + ".wav"), a[0]); }
}
