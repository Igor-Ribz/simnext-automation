# simnext_bootstrap.py
import os, re, time, zipfile, shutil, subprocess, sys, glob
from pathlib import Path

# -------- CONFIG --------
DOWNLOAD_URL = "https://pub-3b0982a0ea494c1997cb1b2555af8641.r2.dev/SIMNext-v1-25-1.zip"
DOWNLOADS_DIR = Path.home() / "Downloads"
WORK_DIR = DOWNLOADS_DIR / "SIMNEXT_AUTO"
COMMON_SILENT_FLAGS = [
    "/S", "/silent", "/verysilent", "/quiet", "/qn", "/SILENT"
]  # tentativas
# ------------------------

def log(msg): print(time.strftime("[%H:%M:%S]"), msg, flush=True)

def find_simnext_exe():
    # 1) Procura em Program Files
    candidates = []
    roots = [os.environ.get("ProgramFiles", r"C:\Program Files"),
             os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]
    for root in roots:
        for pattern in [
            os.path.join(root, "Intelbras", "**", "simnext.exe"),
            os.path.join(root, "SIM*", "**", "simnext.exe"),
            os.path.join(root, "**", "SIM Next", "simnext.exe"),
        ]:
            candidates.extend(glob.glob(pattern, recursive=True))
    # 2) Procura em atalhos do Menu Iniciar
    start_menu = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / r"Microsoft\Windows\Start Menu\Programs"
    for lnk in start_menu.rglob("*.lnk"):
        if "sim next" in lnk.stem.lower() or "intelbras sim" in lnk.stem.lower():
            candidates.append(str(lnk))

    # Dedup & preferência por .exe real
    exe = [c for c in candidates if c.lower().endswith(".exe")]
    if exe:
        return exe[0]
    return candidates[0] if candidates else None

def download_zip(url, target_dir):
    target_dir.mkdir(parents=True, exist_ok=True)
    local_zip = target_dir / "simnext.zip"
    log(f"Baixando ZIP para {local_zip} ...")
    import requests
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(local_zip, "wb") as f:
            for chunk in r.iter_content(chunk_size=1<<20):
                if chunk: f.write(chunk)
    log("Download concluído.")
    return local_zip

def extract_zip(zip_path, target_dir):
    log(f"Extraindo {zip_path}...")
    with zipfile.ZipFile(zip_path, 'r') as z:
        z.extractall(target_dir)
    log("Extração concluída.")
    # retorna possiveis instaladores
    exes = list(target_dir.rglob("*.exe")) + list(target_dir.rglob("*.msi"))
    # filtra coisas genéricas (se preciso)
    return exes

def try_install(installer_path):
    log(f"Tentando instalar: {installer_path}")
    # 1) tentativas silenciosas
    for flag in COMMON_SILENT_FLAGS:
        try:
            log(f"Tentando instalação silenciosa com flag {flag} ...")
            # start /wait para bloquear até terminar
            cmd = f'start /wait "" "{installer_path}" {flag}'
            subprocess.run(cmd, shell=True, check=False)
            time.sleep(5)
            if find_simnext_exe():
                log("Instalação concluída (silenciosa).")
                return True
        except Exception as e:
            log(f"Falha tentativa {flag}: {e}")

    # 2) fallback: execução normal (pode abrir wizard)
    log("Não consegui instalar de forma silenciosa. Abrindo instalador normalmente.")
    subprocess.Popen([str(installer_path)], shell=True)
    log(">>> Conclua o assistente manualmente OU use automação de UI (Fase 2).")
    return False

def open_simnext(exe_or_lnk):
    log(f"Abrindo: {exe_or_lnk}")
    if exe_or_lnk.lower().endswith(".lnk"):
        os.startfile(exe_or_lnk)
    else:
        subprocess.Popen([exe_or_lnk], shell=True)

def main():
    log("=== SIMNEXT Bootstrap ===")
    exe = find_simnext_exe()
    if exe:
        log("SIM Next já instalado.")
        open_simnext(exe)
        return

    log("SIM Next NÃO encontrado. Iniciando instalação.")
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    local_zip = download_zip(DOWNLOAD_URL, WORK_DIR)
    installers = extract_zip(local_zip, WORK_DIR)

    if not installers:
        log("Nenhum instalador encontrado dentro do ZIP. Verifique o pacote.")
        sys.exit(1)

    # heurística: prioriza .exe com 'setup'/'install'
    installers.sort(key=lambda p: (not re.search(r"setup|install|sim|intel", p.name, re.I), p.name.lower()))
    ok = try_install(installers[0])

    # re-checa
    exe = None
    for _ in range(30):  # espera até 30s aparecendo
        exe = find_simnext_exe()
        if exe: break
        time.sleep(1)

    if exe:
        log("Instalado com sucesso.")
        open_simnext(exe)
    else:
        log("Não foi possível confirmar a instalação. Abra o instalador manualmente ou prossiga com automação de UI.")

if __name__ == "__main__":
    main()
