from pathlib import Path
from datetime import datetime
import shutil

p = Path("app/main.py")
s = p.read_text()
imp = "from app.api.field_data import router as field_data_router"
if imp in s:
    raise SystemExit("Route déjà intégrée ; aucune modification.")
anchor = "from app.api.agronomy import router as agronomy_router"
if anchor not in s:
    raise SystemExit("Import attendu absent ; aucune modification.")
backup = p.with_name("main.py.before_field_data_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
shutil.copy2(p, backup)
s = s.replace(anchor, anchor + "\n" + imp)
s += '\napp.include_router(field_data_router, prefix="/api/v1")\n'
p.write_text(s)
print("Sauvegarde :", backup)
