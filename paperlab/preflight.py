"""Read-only Alpaca paper deployment checks. Never creates or submits orders."""
from datetime import datetime, timedelta
from .core import NY, number, timestamp

def inspect(broker, config):
    account = broker.account()
    clock = broker.clock()
    now = timestamp(clock["timestamp"]).astimezone(NY)
    start = now.date()
    if start.year in (2024, 2025):
        raise ValueError("Sealed calendar")
    sessions = broker.calendar(start.isoformat(), (start+timedelta(days=14)).isoformat())
    reasons = []
    if account.get("status") != "ACTIVE" or any(account.get(k) is not False for k in
            ("trading_blocked", "account_blocked")) or account.get("trade_suspended_by_user"):
        reasons.append("account restricted or unverified")
    if not 0 < config.capital <= 10000 or min(number(account["cash"]), number(account["equity"]),
            number(account["buying_power"])) < config.capital:
        reasons.append("budget unavailable or exceeds aggregate ceiling")
    if broker.positions() or broker.open_orders():
        reasons.append("reconcile existing exposure before starting a new portfolio")
    for symbol in config.symbols:
        a = broker.asset(symbol)
        if a.get("class") != "us_equity" or a.get("status") != "active" or a.get("tradable") is not True:
            reasons.append("ineligible asset " + symbol)
    window = None
    for s in sessions:
        def at(field):
            return datetime.fromisoformat(s["date"]+"T"+s[field]).replace(tzinfo=NY)
        opening = at("open")+timedelta(minutes=config.minutes_after_open)
        end = opening+timedelta(minutes=config.entry_window_minutes)
        if now < end and end < at("close"):
            window = [opening.isoformat(),end.isoformat()]
            break
    if not window:
        reasons.append("no compatible session")
    return dict(endpoint="paper",configured_universe=config.symbols,feed=config.feed,
                capital=config.capital,regular_limit_window=window,account_blockers=reasons,
                runner_supports=["regular session day limit rebalancing"],
                unsupported=["opening and closing auction lifecycle","automatic research strategy import"],
                strategy_approved=False,orders_sent=0)
