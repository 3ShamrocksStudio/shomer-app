package exp.probe;
import android.accessibilityservice.AccessibilityService; import android.view.KeyEvent; import android.view.accessibility.AccessibilityEvent;
public class KeyA11y extends AccessibilityService {
  @Override protected void onServiceConnected() { android.util.Log.i("EXP", "a11y connected"); }
  @Override protected boolean onKeyEvent(KeyEvent e) {
    if (e.getAction() == KeyEvent.ACTION_DOWN) android.util.Log.i("EXP", "A11Y key " + KeyEvent.keyCodeToString(e.getKeyCode()) + " interactive=" + Svc.interactive(this));
    return false;
  }
  @Override public void onAccessibilityEvent(AccessibilityEvent e) {}
  @Override public void onInterrupt() {}
}
