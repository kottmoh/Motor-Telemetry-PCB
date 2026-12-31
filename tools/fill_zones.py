import pcbnew as k, sys
from pathlib import Path
p=Path(sys.argv[1]); b=k.LoadBoard(str(p))
print("Loaded", len(list(b.Zones())), flush=True)
b.BuildConnectivity()
print("Built",flush=True)
f=k.ZONE_FILLER(b)
print("Created filler",flush=True)
f.Fill(b.Zones())
print("Filled",flush=True)
b.BuildConnectivity()
k.SaveBoard(str(p),b)
print("Saved",flush=True)
