import asyncio
import json
import subprocess
import time
import urllib.request
import tempfile
import shutil
import websockets
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9222
TARGET_DESKTOP_URL = "http://localhost:8080/"
TARGET_MOBILE_URL = "http://localhost:8080/mobile.html"

async def run_cdp():
    temp_dir = tempfile.mkdtemp(prefix="chrome_test_montages_")
    print(f">>> Launching isolated Chrome: {temp_dir}...")
    chrome_proc = subprocess.Popen([
        CHROME_PATH,
        f"--remote-debugging-port={PORT}",
        f"--user-data-dir={temp_dir}",
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        TARGET_DESKTOP_URL
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        await asyncio.sleep(2.0)
        targets_data = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json").read())
        page_target = [t for t in targets_data if t.get("type") == "page"][0]
        ws_url = page_target["webSocketDebuggerUrl"]

        async with websockets.connect(ws_url, max_size=20*1024*1024) as ws:
            msg_id = 0
            async def send(method, params=None):
                nonlocal msg_id
                msg_id += 1
                payload = {"id": msg_id, "method": method}
                if params:
                    payload["params"] = params
                await ws.send(json.dumps(payload))
                while True:
                    r = json.loads(await ws.recv())
                    if r.get("id") == msg_id:
                        return r.get("result", {})

            await send("Page.enable")
            await send("Runtime.enable")
            
            # Wait for app and scripts initialization
            print("Waiting for app and tutorials initialization...")
            ready = False
            for _ in range(30):
                chk = await send("Runtime.evaluate", {
                    "expression": "typeof window.app !== 'undefined' && typeof window.tutorialsManager !== 'undefined'",
                    "returnByValue": True
                })
                if chk.get("result", {}).get("value") is True:
                    ready = True
                    break
                await asyncio.sleep(0.4)
            assert ready, "Timed out waiting for window.app and window.tutorialsManager initialization"

            # Test Tutorials Manager loaded
            eval_tut = await send("Runtime.evaluate", {
                "expression": """
                (() => {
                    if (!window.tutorialsManager) return { ok: false, error: 'No tutorialsManager' };
                    const tuts = window.MONTAGE_TUTORIALS;
                    const required = ['SA', 'DA', 'VV', 'TL', 'MIN', 'SONNERIE', 'GACHE', 'SIGNALISATION'];
                    for (let r of required) {
                        if (!tuts[r] || !tuts[r].videoUrl || !tuts[r].videoUrl.startsWith('https://www.youtube.com/')) {
                            return { ok: false, error: 'Missing tutorial for ' + r };
                        }
                    }
                    return { ok: true, count: Object.keys(tuts).length };
                })()
                """,
                "returnByValue": True
            })
            val = eval_tut.get("result", {}).get("value", {})
            assert val.get("ok"), f"Tutorials check failed: {val}"
            print(f"[PASS] Tutorials Manager verified with {val.get('count')} educational YouTube tutorials.")

            # Test Montage 4: Sonnerie
            print(">>> Testing Montage 4: Sonnerie...")
            eval_m4 = await send("Runtime.evaluate", {
                "expression": """
                (() => {
                    window.app.setCircuitMode('SONNERIE');
                    const compTypes = window.app.cm.components.map(c => c.type);
                    const hasBreaker = compTypes.includes('disjoncteur');
                    const hasBp = compTypes.includes('push_button');
                    const hasSon = compTypes.includes('sonnerie');
                    
                    // Generate solution
                    window.app.engine.generateSolution();
                    const audit = window.app.engine.evaluateAudit();
                    
                    // Test bell triggering
                    const son = window.app.cm.components.find(c => c.type === 'sonnerie');
                    const bp = window.app.cm.components.find(c => c.type === 'push_button');
                    
                    bp.state.isPressed = true;
                    window.app.engine.simulate();
                    const ringingWhenPressed = son.state.isRinging;
                    
                    bp.state.isPressed = false;
                    window.app.engine.simulate();
                    const ringingWhenReleased = son.state.isRinging;
                    
                    return {
                        ok: hasBreaker && hasBp && hasSon && audit.isValid && ringingWhenPressed && !ringingWhenReleased,
                        auditValid: audit.isValid,
                        checksCount: audit.checks.length,
                        ringingWhenPressed,
                        ringingWhenReleased
                    };
                })()
                """,
                "returnByValue": True
            })
            val = eval_m4.get("result", {}).get("value", {})
            assert val.get("ok"), f"Montage 4 failed: {val}"
            print(f"[PASS] Montage 4 (Sonnerie) verified: Audit valid ({val.get('checksCount')} checks), bell rings on press and stops on release.")

            # Test Montage 5: Gâche électrique
            print(">>> Testing Montage 5: Gâche électrique...")
            eval_m5 = await send("Runtime.evaluate", {
                "expression": """
                (() => {
                    window.app.setCircuitMode('GACHE');
                    const compTypes = window.app.cm.components.map(c => c.type);
                    const hasS1 = compTypes.includes('push_button');
                    const hasQ = compTypes.includes('contact_cle');
                    const hasGache = compTypes.includes('gache');
                    
                    // Generate solution
                    window.app.engine.generateSolution();
                    const audit = window.app.engine.evaluateAudit();
                    
                    const gache = window.app.cm.components.find(c => c.type === 'gache');
                    const s1 = window.app.cm.components.find(c => c.type === 'push_button');
                    const q_cle = window.app.cm.components.find(c => c.type === 'contact_cle');
                    
                    // Initially locked
                    window.app.engine.simulate();
                    const initLocked = !gache.state.isUnlocked;
                    
                    // Test S1 unlocks
                    s1.state.isPressed = true;
                    window.app.engine.simulate();
                    const s1Unlocked = gache.state.isUnlocked;
                    s1.state.isPressed = false;
                    window.app.engine.simulate();
                    
                    // Test Q key switch unlocks
                    q_cle.state.isClosed = true;
                    window.app.engine.simulate();
                    const qUnlocked = gache.state.isUnlocked;
                    q_cle.state.isClosed = false;
                    window.app.engine.simulate();
                    const qLockedAgain = !gache.state.isUnlocked;
                    
                    return {
                        ok: hasS1 && hasQ && hasGache && audit.isValid && initLocked && s1Unlocked && qUnlocked && qLockedAgain,
                        auditValid: audit.isValid,
                        initLocked,
                        s1Unlocked,
                        qUnlocked,
                        qLockedAgain
                    };
                })()
                """,
                "returnByValue": True
            })
            val = eval_m5.get("result", {}).get("value", {})
            assert val.get("ok"), f"Montage 5 failed: {val}"
            print(f"[PASS] Montage 5 (Gâche électrique) verified: Audit valid, opens on S1 press, opens on Key switch Q turn.")

            # Test Montage 6: Signalisation Jour/Nuit
            print(">>> Testing Montage 6: Commande à distance et signalisation Jour/Nuit...")
            eval_m6 = await send("Runtime.evaluate", {
                "expression": """
                (() => {
                    window.app.setCircuitMode('SIGNALISATION');
                    const compTypes = window.app.cm.components.map(c => c.type);
                    
                    // Generate solution
                    window.app.engine.generateSolution();
                    const audit = window.app.engine.evaluateAudit();
                    
                    const son = window.app.cm.components.find(c => c.type === 'sonnerie');
                    const gache = window.app.cm.components.find(c => c.type === 'gache');
                    const s2 = window.app.cm.getComponentById('s2');
                    const s1 = window.app.cm.getComponentById('s1');
                    const s3 = window.app.cm.getComponentById('s3');
                    const q_jn = window.app.cm.getComponentById('q_jn');
                    
                    // 1. JOUR MODE (position 2)
                    q_jn.state.position = 2;
                    s2.state.isPressed = true;
                    window.app.engine.simulate();
                    const jourS2GacheUnlocked = gache.state.isUnlocked;
                    const jourS2SonSilent = !son.state.isRinging;
                    s2.state.isPressed = false;
                    
                    // 2. NUIT MODE (position 1)
                    q_jn.state.position = 1;
                    s2.state.isPressed = true;
                    window.app.engine.simulate();
                    const nuitS2GacheLocked = !gache.state.isUnlocked;
                    const nuitS2SonRinging = son.state.isRinging;
                    s2.state.isPressed = false;
                    
                    // 3. S1 (interior) always unlocks gache
                    s1.state.isPressed = true;
                    window.app.engine.simulate();
                    const s1AlwaysOpens = gache.state.isUnlocked;
                    s1.state.isPressed = false;
                    
                    // 4. S3 (guard) always unlocks gache
                    s3.state.isPressed = true;
                    window.app.engine.simulate();
                    const s3AlwaysOpens = gache.state.isUnlocked;
                    s3.state.isPressed = false;
                    
                    return {
                        ok: audit.isValid && jourS2GacheUnlocked && jourS2SonSilent && nuitS2GacheLocked && nuitS2SonRinging && s1AlwaysOpens && s3AlwaysOpens,
                        auditValid: audit.isValid,
                        jourS2GacheUnlocked,
                        jourS2SonSilent,
                        nuitS2GacheLocked,
                        nuitS2SonRinging,
                        s1AlwaysOpens,
                        s3AlwaysOpens
                    };
                })()
                """,
                "returnByValue": True
            })
            val = eval_m6.get("result", {}).get("value", {})
            assert val.get("ok"), f"Montage 6 failed: {val}"
            print(f"[PASS] Montage 6 (Signalisation Jour/Nuit) verified: In Jour mode S2 unlocks gâche, in Nuit mode S2 rings bell, S1 & S3 always open door.")

            # Test Exam Mode Grading for New Montages
            print(">>> Testing Exam Mode Grading for New Montages...")
            eval_exam = await send("Runtime.evaluate", {
                "expression": """
                (() => {
                    const grader = window.app.examManager.gradingEngine;
                    
                    // 1. Grade build_sonnerie
                    window.app.setCircuitMode('SONNERIE');
                    window.app.engine.generateSolution();
                    const exSon = window.app.examManager.getExercises().find(e => e.id === 'build_sonnerie');
                    const repSon = grader.gradeExam(exSon);
                    
                    // 2. Grade build_gache
                    window.app.setCircuitMode('GACHE');
                    window.app.engine.generateSolution();
                    const exGache = window.app.examManager.getExercises().find(e => e.id === 'build_gache');
                    const repGache = grader.gradeExam(exGache);
                    
                    // 3. Grade build_signalisation
                    window.app.setCircuitMode('SIGNALISATION');
                    window.app.engine.generateSolution();
                    const exSig = window.app.examManager.getExercises().find(e => e.id === 'build_signalisation');
                    const repSig = grader.gradeExam(exSig);
                    
                    return {
                        ok: repSon.passed && repSon.totalScore === 100 &&
                            repGache.passed && repGache.totalScore === 100 &&
                            repSig.passed && repSig.totalScore === 100,
                        scoreSon: repSon.totalScore,
                        scoreGache: repGache.totalScore,
                        scoreSig: repSig.totalScore
                    };
                })()
                """,
                "returnByValue": True
            })
            val = eval_exam.get("result", {}).get("value", {})
            assert val.get("ok"), f"Exam grading failed: {val}"
            print(f"[PASS] Exam Mode grading evaluated 100/100 for Sonnerie, Gâche, and Signalisation solutions!")

            # 2. TEST MOBILE
            print(">>> Loading Mobile simulator...")
            await send("Page.navigate", {"url": TARGET_MOBILE_URL})
            await asyncio.sleep(2.0)

            eval_mob = await send("Runtime.evaluate", {
                "expression": """
                (() => {
                    const mApp = window.mobileApp;
                    if (!mApp) return { ok: false, error: 'No mobileApp' };
                    
                    mApp.setCircuitMode('SONNERIE');
                    const sonCount = mApp.cm.components.length;
                    
                    mApp.setCircuitMode('GACHE');
                    const gacheCount = mApp.cm.components.length;
                    
                    mApp.setCircuitMode('SIGNALISATION');
                    const sigCount = mApp.cm.components.length;
                    
                    return {
                        ok: sonCount === 3 && gacheCount === 4 && sigCount === 7,
                        sonCount,
                        gacheCount,
                        sigCount
                    };
                })()
                """,
                "returnByValue": True
            })
            val = eval_mob.get("result", {}).get("value", {})
            assert val.get("ok"), f"Mobile check failed: {val}"
            print(f"[PASS] Mobile simulator layout verified: Sonnerie ({val.get('sonCount')}), Gâche ({val.get('gacheCount')}), Signalisation ({val.get('sigCount')} comps).")

            print("\n>>> ALL NEW MONTAGES AND YOUTUBE TUTORIAL TESTS PASSED 100% SUCCESS!")

    finally:
        chrome_proc.terminate()
        try:
            chrome_proc.wait(timeout=2)
        except Exception:
            chrome_proc.kill()
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    asyncio.run(run_cdp())
