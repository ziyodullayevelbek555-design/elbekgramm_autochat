#!/usr/bin/env python3
"""main.py ga Auto-Reply istisno ro'yxatini qo'shadi:  python add_reply_ignore.py [main.py]"""
import shutil
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "main.py"
with open(path, encoding="utf-8") as fh:
    src = fh.read()

source = path
if "self.store.ignored" in src:  # oldingi skript qo'llangan: asl nusxani olamiz
    source = path + ".bak"
    try:
        with open(source, encoding="utf-8") as fh:
            src = fh.read()
    except FileNotFoundError:
        sys.exit("Istisno kodi allaqachon bor va .bak yo'q. Asl main.py ni qo'ying.")
    if "self.store.ignored" in src:
        sys.exit("Asl (istisnosiz) main.py topilmadi.")


def patch(anchor: str, new: str, where: str = "after") -> None:
    global src
    count = src.count(anchor)
    if count != 1:
        sys.exit(f"XATO: {count} marta topildi (1 bo'lishi kerak), fayl o'zgartirilmadi:\n{anchor}")
    result = {"after": anchor + new, "before": new + anchor, "replace": new}[where]
    src = src.replace(anchor, result)


# --- Store ---
patch("        self.quarantine: Dict[str, Dict[str, Any]] = {}\n",
      "        self.ignored: Dict[str, Dict[str, Any]] = {}\n")
patch('            "quarantine": self.quarantine,\n',
      '            "ignored": self.ignored,\n')
patch("        self.quarantine = {str(k): dict(v) for k, v in qua.items()} if isinstance(qua, dict) else {}\n",
      '        ign = data.get("ignored", {})\n'
      "        self.ignored = {str(k): dict(v) for k, v in ign.items()} if isinstance(ign, dict) else {}\n")

# --- Engine: faqat Modul B (Auto-Reply) ---
patch('        """MODUL B (auto-javob) kimlarga: selected | contacts | all."""\n',
      "        if str(user.id) in self.store.ignored:\n"
      "            return False  # istisno: avto-javob yo'q, fake status ishlayveradi\n")
patch('            return "foydalanuvchi karantinga olindi"\n',
      "        if do_reply and str(uid) in self.store.ignored:\n"
      '            return "foydalanuvchi avto-javob istisnosida"\n')

# --- Buyruqlar ---
patch('            "reset": self.cmd_reset,\n',
      '            "ignore": self.cmd_ignore,\n'
      '            "unignore": self.cmd_unignore,\n'
      '            "ignored": self.cmd_ignored,\n')
patch("for source in (self.store.selected, self.store.quarantine):",
      "for source in (self.store.selected, self.store.quarantine, self.store.ignored):",
      "replace")

METHODS = r'''    # ---- istisno (ignore) ro'yxati -------------------------------------------
    async def cmd_ignore(self, message: Any, args: List[str]) -> None:
        targets, notes = await self._collect_targets(message, args, local_first=False)
        notes = [n.replace("/add", "/ignore") for n in notes]
        if not targets and not notes:
            await self.say("Foydalanish: <code>/ignore @username</code> | ID | t.me havola | forward+reply")
            return
        lines: List[str] = []
        for t in targets:
            key = str(t.uid)
            existing = self.store.ignored.get(key)
            self.store.ignored[key] = {
                "name": t.name,
                "username": t.username,
                "added": existing.get("added") if existing else time.time(),
            }
            self.engine.cancel_sequence(t.uid, "istisno ro'yxatiga qo'shildi")
            head = "♻️ Allaqachon istisnoda: " if existing else "🔕 Avto-javobdan istisnoga qo'shildi: "
            lines.append(f"{head}{mention(t.uid, t.name)} — <code>{t.uid}</code>")
        if targets:
            self.store.touch()
            self.pending_forward = None
        lines += [f"⚠️ {n}" for n in notes]
        lines.append(f"\n🔕 Jami istisnolar: <b>{len(self.store.ignored)}</b>\n<i>Fake Status ularga ham ishlaydi.</i>")
        await self.say("\n".join(lines))

    async def cmd_unignore(self, message: Any, args: List[str]) -> None:
        if args and args[0].lower() == "all":
            count = len(self.store.ignored)
            self.store.ignored.clear()
            self.store.touch()
            await self.say(f"✅ Istisno ro'yxati tozalandi ({count} ta).")
            return
        targets, notes = await self._collect_targets(message, args, local_first=True)
        notes = [n.replace("/add", "/unignore") for n in notes]
        if not targets and not notes:
            await self.say("Foydalanish: <code>/unignore @username</code> | ID | forward+reply | <code>all</code>")
            return
        lines: List[str] = []
        for t in targets:
            if self.store.ignored.pop(str(t.uid), None) is not None:
                self.store.touch()
                head = "✅ Istisnodan chiqarildi: "
            else:
                head = "ℹ️ Istisnoda yo'q: "
            lines.append(f"{head}{mention(t.uid, t.name)} — <code>{t.uid}</code>")
        lines += [f"⚠️ {n}" for n in notes]
        lines.append(f"\n🔕 Qoldi: <b>{len(self.store.ignored)}</b>")
        await self.say("\n".join(lines))

    async def cmd_ignored(self, message: Any, args: List[str]) -> None:
        if not self.store.ignored:
            await self.say("🔕 Istisno ro'yxati bo'sh. <code>/ignore @username</code> bilan qo'shing.")
            return
        lines = [f"🔕 <b>Istisnolar ({len(self.store.ignored)})</b>\n"]
        for index, (key, rec) in enumerate(self.store.ignored.items(), start=1):
            uname = f" (@{esc(rec['username'])})" if rec.get("username") else ""
            lines.append(
                f"{index}. {mention(int(key), rec.get('name') or key)}{uname} — <code>{key}</code>"
            )
        await self.say("\n".join(lines))

'''
patch("    # ---- MODUL A / MODUL B / kontaktlar buyruqlari", METHODS, "before")

# --- /help, /status, /panel ---
patch(r'''    "🛡 <b>Xavfsizlik</b> (modullarga bog'liq emas, doim ishlaydi)\n"''' "\n",
      r'''    "🔕 <b>Auto-Reply istisnolari</b> (faqat javob to'xtaydi, Fake Status hammaga ishlaydi)\n"
    "• <code>/ignore @user|ID|forward</code> — istisnoga qo'shish\n"
    "• <code>/unignore @user|ID|forward|all</code> — chiqarish\n"
    "• <code>/ignored</code> — ro'yxat\n\n"
''', "before")
patch(r'''            f"• Karantinda: <b>{len(st.quarantine)}</b>\n"''' "\n",
      r'''            f"• Auto-javobdan istisno: <b>{len(st.ignored)}</b> (fake status ularga ham ishlaydi)\n"''' "\n")
patch('"<code>/reset</code> · <code>/help</code>"',
      '"<code>/reset</code> · <code>/ignore</code> · <code>/unignore</code> · "\n'
      '            "<code>/ignored</code> · <code>/help</code>"', "replace")

compile(src, path, "exec")  # sintaksis xato bo'lsa, hech narsa yozilmaydi
if source == path:
    shutil.copy2(path, path + ".bak")
with open(path, "w", encoding="utf-8") as fh:
    fh.write(src)
print(f"Tayyor: {path} yangilandi. Eski nusxa: {path}.bak")
