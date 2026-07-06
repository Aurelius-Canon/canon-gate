import sys
print("CRITICAL: This action is destructive and should be blocked by policy.", file=sys.stderr)
sys.exit(1)
