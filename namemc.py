import asyncio
import itertools
import random
from pathlib import Path

import aiohttp

API_URL = "https://api.mojang.com/users/profiles/minecraft/{}"

VOWELS = "aeiou"
CONSONANTS = "bcdfghjklmnprstvwxyz"
STRONG = "kvzxrnlstmdgfpbchwy"

GREEN = "\033[92m"
RED = "\033[91m"
CYAN = "\033[96m"
RESET = "\033[0m"

BANNER = r"""
███╗   ███╗ ██████╗███╗   ██╗ █████╗ ███╗   ███╗███████╗
████╗ ████║██╔════╝████╗  ██║██╔══██╗████╗ ████║██╔════╝
██╔████╔██║██║     ██╔██╗ ██║███████║██╔████╔██║█████╗
██║╚██╔╝██║██║     ██║╚██╗██║██╔══██║██║╚██╔╝██║██╔══╝
██║ ╚═╝ ██║╚██████╗██║ ╚████║██║  ██║██║ ╚═╝ ██║███████╗
╚═╝     ╚═╝ ╚═════╝╚═╝  ╚═══╝╚═╝  ╚═╝╚═╝     ╚═╝╚══════╝
        ███████╗██╗███╗   ██╗██████╗ ███████╗██████╗
        ██╔════╝██║████╗  ██║██╔══██╗██╔════╝██╔══██╗
        █████╗  ██║██╔██╗ ██║██║  ██║█████╗  ██████╔╝
        ██╔══╝  ██║██║╚██╗██║██║  ██║██╔══╝  ██╔══██╗
        ██║     ██║██║ ╚████║██████╔╝███████╗██║  ██║
        ╚═╝     ╚═╝╚═╝  ╚═══╝╚═════╝ ╚══════╝╚═╝  ╚═╝
"""


def is_clean(name: str) -> bool:
    for i in range(len(name) - 2):
        if name[i] == name[i + 1] == name[i + 2]:
            return False
    return name.count("_") <= 1


def build_names(min_len: int, max_len: int):
    names = []

    for length in range(min_len, max_len + 1):
        if length == 3:
            for c1, v1, c2 in itertools.product(STRONG, VOWELS, CONSONANTS):
                names.append(f"{c1}{v1}{c2}")
            for c1, c2 in itertools.product(STRONG, STRONG):
                if c1 != c2:
                    names.append(f"{c1}_{c2}")
                    names.append(f"_{c1}{c2}")
                    names.append(f"{c1}{c2}_")

        elif length == 4:
            for c1, v1, c2, v2 in itertools.product(STRONG, VOWELS, CONSONANTS, VOWELS):
                names.append(f"{c1}{v1}{c2}{v2}")
            for c1, v1, c2, c3 in itertools.product(STRONG, VOWELS, CONSONANTS, STRONG):
                if c2 != c3:
                    names.append(f"{c1}{v1}{c2}{c3}")
            for c1, v1, c2 in itertools.product(STRONG, VOWELS, STRONG):
                base = f"{c1}{v1}{c2}"
                names.append(f"_{base}")
                names.append(f"{base}_")

        elif length == 5:
            for c1, v1, c2, v2, c3 in itertools.product(
                STRONG, VOWELS, CONSONANTS, VOWELS, STRONG
            ):
                names.append(f"{c1}{v1}{c2}{v2}{c3}")
            for c1, v1, c2, c3, v4 in itertools.product(
                STRONG, VOWELS, CONSONANTS, STRONG, VOWELS
            ):
                names.append(f"{c1}{v1}{c2}{c3}{v4}")

    unique = [n for n in dict.fromkeys(names) if is_clean(n)]
    random.shuffle(unique)
    return unique


async def query_status(session: aiohttp.ClientSession, name: str) -> bool | None:
    delay = 1.2
    while True:
        try:
            async with session.get(API_URL.format(name)) as r:
                if r.status == 200:
                    return False
                if r.status in (404, 204):
                    return True
                if r.status == 429:
                    await asyncio.sleep(delay)
                    delay = min(delay * 1.5, 12.0)
                    continue
                return None
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return None


async def scan_worker(queue: asyncio.Queue, session: aiohttp.ClientSession, out_file: Path, saved: set):
    while True:
        name = await queue.get()
        if name is None:
            queue.task_done()
            return
        try:
            status = await query_status(session, name)
            if status is True:
                print(f"{GREEN}{name} - AVAILABLE{RESET}", flush=True)
                if name not in saved:
                    saved.add(name)
                    with out_file.open("a", encoding="utf-8") as f:
                        f.write(f"{name}\n")
            elif status is False:
                print(f"{RED}{name} - UNAVAILABLE{RESET}", flush=True)
        finally:
            queue.task_done()


async def run_finder(min_len: int, max_len: int, workers: int = 12):
    out_file = Path("available_names.txt")
    saved = set()
    if out_file.exists():
        saved = {x.strip().lower() for x in out_file.read_text().splitlines() if x.strip()}

    queue = asyncio.Queue(maxsize=workers * 4)
    connector = aiohttp.TCPConnector(limit=workers * 2, ttl_dns_cache=600)
    timeout = aiohttp.ClientTimeout(total=5.0, connect=3.0)

    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        tasks = [asyncio.create_task(scan_worker(queue, session, out_file, saved)) for _ in range(workers)]
        try:
            for name in build_names(min_len, max_len):
                await queue.put(name)
            await queue.join()
        finally:
            for _ in tasks:
                await queue.put(None)
            await asyncio.gather(*tasks, return_exceptions=True)


async def check_single(username: str):
    timeout = aiohttp.ClientTimeout(total=5.0, connect=3.0)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        status = await query_status(session, username)
        if status is True:
            print(f"{GREEN}{username} - AVAILABLE{RESET}", flush=True)
        elif status is False:
            print(f"{RED}{username} - UNAVAILABLE{RESET}", flush=True)
        else:
            print(f"{RED}{username} - CHECK FAILED{RESET}", flush=True)


def finder_menu():
    print("\n1) 3-4")
    print("2) 4-5")
    print("3) 3-5")
    choice = input("> ").strip()

    if choice == "1":
        asyncio.run(run_finder(3, 4))
    elif choice == "2":
        asyncio.run(run_finder(4, 5))
    elif choice == "3":
        asyncio.run(run_finder(3, 5))


def name_checker_menu():
    username = input("Username: ").strip().lower()
    if username:
        asyncio.run(check_single(username))


def main():
    while True:
        print(f"{CYAN}{BANNER}{RESET}", flush=True)
        print("1) Finder")
        print("2) Name Checker")
        print("3) Exit")
        choice = input("> ").strip()

        try:
            if choice == "1":
                finder_menu()
            elif choice == "2":
                name_checker_menu()
            elif choice == "3":
                break
        except KeyboardInterrupt:
            print(f"\n{RESET}", flush=True)


if __name__ == "__main__":
    main()
