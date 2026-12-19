# MCName Finder

Async CLI that generates short Minecraft usernames (3, 4 or 5 characters) and checks which ones are still free through Mojang's API.

```bash
git clone https://github.com/AKA-CAPTAIN/mcname-finder.git
cd mcname-finder
pip install -r requirements.txt
python namemc.py
```

It prints the candidates it tried and which ones came back available. The Mojang endpoint has rate limits, so do not hammer it.

MIT, copyright (c) 2026 AKA-CAPTAIN.
