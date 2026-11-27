import UIKit
class AppDelegate: UIResponder {
  func launched() { let d = UserDefaults.standard; let t = ProcessInfo.processInfo.systemUptime; print(d, t) }
}
