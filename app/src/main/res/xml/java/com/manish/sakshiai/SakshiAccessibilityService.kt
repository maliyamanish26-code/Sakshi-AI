package com.manish.sakshiai

import android.accessibilityservice.AccessibilityService
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class SakshiAccessibilityService : AccessibilityService() {
    companion object {
        var instance: SakshiAccessibilityService? = null
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {}
    override fun onInterrupt() {}

    fun clickByText(target: String): Boolean {
        val root = rootInActiveWindow ?: return false
        val nodes = root.findAccessibilityNodeInfosByText(target)
        for (node in nodes) {
            var curr: AccessibilityNodeInfo? = node
            while (curr != null) {
                if (curr.isClickable) {
                    curr.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                    return true
                }
                curr = curr.parent
            }
        }
        return false
    }

    fun goHome() { performGlobalAction(GLOBAL_ACTION_HOME) }
    fun goBack() { performGlobalAction(GLOBAL_ACTION_BACK) }
}
