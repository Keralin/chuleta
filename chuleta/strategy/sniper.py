"""Ghost-mode sniper: bid in the last seconds of an auction, never before.

The plan (market ids and caps) is armed during the day; a cron launches `run`
a few minutes before the league's daily cycle. For each target the loop reads
the live market and, in the final seconds, bids:

- alone (no rival bid): current value + 10 EUR, ~15 s before the close;
- contested: the authorized cap, but only inside the last minute, since the
  bid count is public and an early strike invites a counter-raise. Auctions
  are sealed, so the cap is our one true bid.

Bids are placed on the live market value (never on the stale listing price),
an existing own bid is modified rather than duplicated, and a rejection keeps
whatever bid already stands.

Caps are never left round: rivals bid round figures (30M, 36M), and a tie is a
coin flip we can lose for free, so `arm` nudges a round cap up by a thousand.
"""

import json
import os
import threading
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .. import config
from ..api import ApiError

CUSHION = 10
FINAL_ALONE = 15
FINAL_CONTESTED = 60
POLL = 3
MAX_READ_ERRORS = 5
RETRY_FLOOR = 2  # seconds before the close under which a failed bid is not retried
PLAN = os.path.join(config.STATE, "sniper.json")


def _load():
    try:
        with open(PLAN, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(plan):
    os.makedirs(config.STATE, exist_ok=True)
    with open(PLAN, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1)


TIE_BREAKER = 1_000   # added to a round cap so a rival's round bid never ties us
ROUND_TO = 100_000    # what counts as "a round figure" someone else may also bid


def unround(cap):
    """A cap nobody else will match by accident: 36.000.000 -> 36.001.000."""
    cap = int(cap)
    return cap + TIE_BREAKER if cap % ROUND_TO == 0 else cap


def arm(market_id, cap):
    plan = [t for t in _load() if t["market_id"] != str(market_id)]
    plan.append({"market_id": str(market_id), "cap": unround(cap)})
    _save(plan)
    return plan


def clear():
    _save([])


def targets():
    return _load()


def decide(value, rival_bids, seconds_left, cap, alone_final=FINAL_ALONE, contested_final=FINAL_CONTESTED):
    """Amount to bid now, or None to keep waiting."""
    if rival_bids > 0:
        return cap if seconds_left <= contested_final else None
    if seconds_left <= alone_final:
        return min(cap, value + CUSHION)
    return None


def _seconds_left(close_iso, now=None):
    try:
        close = datetime.fromisoformat(close_iso)
    except (TypeError, ValueError):
        return 3600.0
    if close.tzinfo is None:
        close = close.replace(tzinfo=timezone.utc)
    return (close - (now or datetime.now(timezone.utc))).total_seconds()


def snipe(client, league_id, market_id, cap, dry_run=False, log=print, sleep=time.sleep, clock=None):
    """Watch one auction until it closes and bid at the right moment."""
    name, errors = market_id, 0
    while True:
        try:
            market = client.market(league_id)
        except Exception as e:
            errors += 1
            log(f"[sniper] {name}: market read failed ({str(e)[:80]}), retry {errors}/{MAX_READ_ERRORS}")
            if errors >= MAX_READ_ERRORS:
                return None
            sleep(2)
            continue
        el = next((e for e in market if str(e.get("id")) == str(market_id)), None)
        if not el:
            log(f"[sniper] {name}: not in the market any more.")
            return None
        name = el["playerMaster"].get("nickname", market_id)
        value = int(el["playerMaster"].get("marketValue") or 0)
        left = _seconds_left(el.get("expirationDate"), clock() if clock else None)
        mine = el.get("bid")
        rivals = max(0, int(el.get("numberOfBids") or 0) - (1 if mine else 0))
        amount = decide(value, rivals, left, cap)
        if amount is not None and mine and amount <= int(mine.get("money") or 0):
            log(f"[sniper] {name}: standing bid {mine['money']:,} already covers {amount:,}.")
            return None
        if amount is not None:
            if dry_run:
                log(f"[sniper] {name}: WOULD BID {amount:,} (rivals={rivals}, {int(left)}s left)")
                return {"dry_run": True, "amount": amount}
            try:
                resp = (client.modify_bid(league_id, market_id, mine["id"], amount) if mine
                        else client.bid(league_id, market_id, amount))
            except ApiError as e:
                log(f"[sniper] {name}: bid of {amount:,} rejected ({e}); keeping what stands.")
                return None
            except Exception as e:
                # a timeout may still have landed the bid; the market read on the
                # next pass shows it as our own and stops before bidding twice
                if left <= RETRY_FLOOR:
                    log(f"[sniper] {name}: bid of {amount:,} failed ({str(e)[:80]}) with no time left.")
                    return None
                log(f"[sniper] {name}: bid of {amount:,} failed ({str(e)[:80]}); retrying.")
                sleep(1)
                continue
            log(f"[sniper] {name}: BID {amount:,} placed (rivals={rivals}, {int(left)}s left)")
            return resp
        if left <= 0:
            log(f"[sniper] {name}: closed without bidding.")
            return None
        sleep(min(30, left - 90) if left > 90 else min(POLL, max(1, left - FINAL_ALONE)))


def run(client, league_id, dry_run=False, log=print):
    plan = _load()
    if not plan:
        return
    log(f"[sniper] {len(plan)} target(s)")
    threads = [threading.Thread(target=snipe, kwargs=dict(client=client, league_id=league_id, market_id=t["market_id"],
                                                          cap=t["cap"], dry_run=dry_run, log=log), daemon=True) for t in plan]
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=1200)  # a wedged call must never keep the cron alive for hours
    if not dry_run:
        clear()


LEAGUE_TZ = "Europe/Madrid"  # the game's clock: a league's cycle keeps its Madrid hour across DST


def cycle_local(client, league_id):
    """(hour, minute) in Madrid time at which this league's auctions resolve,
    read from the expiration times of the system's listings. None if the market is empty."""
    for e in client.market(league_id):
        if e.get("discr") == "marketPlayerTeam":
            continue  # a manager's listing expires three days after it went up, at any hour
        try:
            close = datetime.fromisoformat(e["expirationDate"]).astimezone(ZoneInfo(LEAGUE_TZ))
            return close.hour, close.minute
        except (KeyError, TypeError, ValueError):
            continue
    return None


def cron_line(hour, minute, command, lead_minutes=5):
    """Crontab entry firing `lead_minutes` before a cycle at `hour:minute`
    Madrid time. A fixed UTC hour drifts by one when Spain changes clocks and
    then fires after the auctions closed, so it runs at that minute of every
    hour and only goes on when Madrid's hour matches."""
    h, m = divmod((hour * 60 + minute - lead_minutes) % (24 * 60), 60)
    return f'{m} * * * * [ "$(TZ={LEAGUE_TZ} date +\\%H)" = {h:02d} ] && {command} >> sniper.log 2>&1'
