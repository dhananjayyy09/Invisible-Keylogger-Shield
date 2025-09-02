import os
import platform

def alert_user(proc):
    print(f"[⚠️ ALERT] Suspicious process detected: {proc.info['name']} (PID: {proc.info['pid']})")
    response = input("Do you want to terminate it? (y/n): ").strip().lower()
    if response == 'y':
        try:
            proc.terminate()
            print("✅ Process terminated.")
        except Exception as e:
            print(f"❌ Error terminating: {e}")
