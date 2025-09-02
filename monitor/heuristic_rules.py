def is_suspicious(proc):
    name = proc.info['name'] or ''
    exe = proc.info.get('exe', '') or ''
    keywords = ['keylog', 'hook', 'intercept', 'spy', 'logger']
    for kw in keywords:
        if kw in name.lower() or kw in str(exe).lower():
            return True
    return False
