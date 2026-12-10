package exp.probe;
import android.app.Activity; import android.content.Intent; import android.os.Bundle;
public class Main extends Activity {
  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    String mode = getIntent().getStringExtra("mode");
    Intent i = new Intent(this, Svc.class).putExtra("mode", mode == null ? "none" : mode);
    if ("stop".equals(mode)) stopService(i); else startForegroundService(i);
    finish();
  }
}
