import zipfile, os, sys

src = sys.argv[1]
out = sys.argv[2]

# .git was 47% of the previous arcade build and carried the whole repo history
# into a distributed file. tools/ is source-side only, per the mod's own docs.
# AGENTS.md and CLAUDE.md are instructions for whoever works on the mod, not
# part of it; README.md and credits.txt are, and credits.txt has to ship for
# the Font Awesome attribution.
SKIP_DIRS = {'.git', 'tools', '__pycache__'}
SKIP_FILES = {'AGENTS.md', 'CLAUDE.md', 'HANDOFF.md', 'AUDIT-GAMEPLAY.md',
              'AUDIT-SCALING.md', 'PLAN.md',
              '.gitignore', '.gitattributes'}

files = []
for root, dirs, fs in os.walk(src):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for f in fs:
        if f in SKIP_FILES:
            continue
        full = os.path.join(root, f)
        rel = os.path.relpath(full, src).replace(os.sep, '/')
        files.append((full, rel))
files.sort(key=lambda t: t[1])

with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for full, rel in files:
        z.write(full, rel)

print("wrote %s" % out)
print("  entries: %d   size: %d bytes" % (len(files), os.path.getsize(out)))
top = {}
for _, rel in files:
    k = rel.split('/')[0] if '/' in rel else rel
    top[k] = top.get(k, 0) + 1
for k in sorted(top):
    print("    %-24s %d" % (k, top[k]))
