"""Rule evaluation against event context and recent account activity."""
from datetime import datetime, timedelta, timezone
import sqlite3
from app.config import (
    AMOUNT_SPIKE_MINIMUM_HISTORY, AMOUNT_SPIKE_MULTIPLIER,
    AUTO_BLOCK_CARD_THRESHOLD, DECLINE_THRESHOLD, LARGE_TRANSACTION_AMOUNT,
    REVIEW_THRESHOLD, RULES, UNUSUAL_ACTIVITY_END_HOUR,
    UNUSUAL_ACTIVITY_START_HOUR, VELOCITY_AMOUNT_THRESHOLD,
    VELOCITY_TRANSACTION_LIMIT, VELOCITY_WINDOW_MINUTES,
)


def evaluate(connection: sqlite3.Connection, event: dict, occurred_at: datetime) -> dict:
    score = 0
    reasons: list[dict] = []

    def add(code: str) -> None:
        nonlocal score
        rule = RULES[code]
        if rule.enabled:
            score += rule.score
            reasons.append({"code": rule.code, "description": rule.description, "score": rule.score})

    account_id = event["account_id"]
    if event["amount"] >= LARGE_TRANSACTION_AMOUNT:
        add("large_transaction")

    since = (occurred_at - timedelta(minutes=VELOCITY_WINDOW_MINUTES)).isoformat()
    recent = connection.execute(
        """SELECT country,device_id,decision,amount,currency,merchant_id,ip_address
           FROM transactions WHERE account_id=? AND occurred_at>=?
           ORDER BY occurred_at DESC LIMIT 100""",
        (account_id, since),
    ).fetchall()
    if len(recent) >= VELOCITY_TRANSACTION_LIMIT - 1:
        add("rapid_spend")
    same_currency_total = sum(
        row["amount"] for row in recent if row["currency"] == event["currency"].upper()
    )
    if same_currency_total + event["amount"] >= VELOCITY_AMOUNT_THRESHOLD:
        add("high_velocity_value")
    if recent and event.get("country") and all(row["country"] != event["country"] for row in recent):
        add("unusual_country")
    if event.get("device_id"):
        known = connection.execute(
            "SELECT 1 FROM transactions WHERE account_id=? AND device_id=? LIMIT 1",
            (account_id, event["device_id"]),
        ).fetchone()
        if not known:
            add("new_device")
    if event.get("merchant_id"):
        known_merchant = connection.execute(
            "SELECT 1 FROM transactions WHERE account_id=? AND merchant_id=? LIMIT 1",
            (account_id, event["merchant_id"]),
        ).fetchone()
        if not known_merchant:
            add("new_merchant")
    if event.get("ip_address"):
        known_ip = connection.execute(
            "SELECT 1 FROM transactions WHERE account_id=? AND ip_address=? LIMIT 1",
            (account_id, event["ip_address"]),
        ).fetchone()
        if not known_ip:
            add("new_ip")

    history = connection.execute(
        """SELECT amount FROM transactions WHERE account_id=? AND currency=?
           AND occurred_at<? ORDER BY occurred_at DESC LIMIT 30""",
        (account_id, event["currency"].upper(), occurred_at.isoformat()),
    ).fetchall()
    if len(history) >= AMOUNT_SPIKE_MINIMUM_HISTORY:
        typical = sum(row["amount"] for row in history) / len(history)
        if typical > 0 and event["amount"] >= typical * AMOUNT_SPIKE_MULTIPLIER:
            add("amount_spike")
    if event["channel"] == "card_not_present":
        add("card_not_present")

    if UNUSUAL_ACTIVITY_START_HOUR <= occurred_at.hour < UNUSUAL_ACTIVITY_END_HOUR:
        add("night_activity")

    declined = connection.execute(
        "SELECT COUNT(*) AS n FROM transactions WHERE account_id=? AND decision='decline' AND occurred_at>=?",
        (account_id, (occurred_at - timedelta(hours=24)).isoformat()),
    ).fetchone()["n"]
    if declined >= 2:
        add("repeated_declines")

    account = connection.execute("SELECT last_profile_change_at FROM accounts WHERE id=?", (account_id,)).fetchone()
    if account and account["last_profile_change_at"]:
        try:
            changed = datetime.fromisoformat(account["last_profile_change_at"])
            if changed.tzinfo is None:
                changed = changed.replace(tzinfo=timezone.utc)
            if occurred_at - changed <= timedelta(hours=24):
                add("account_change")
        except ValueError:
            pass

    score = min(score, 100)
    decision = "decline" if score >= DECLINE_THRESHOLD else "review" if score >= REVIEW_THRESHOLD else "approve"
    mitigation = "none"
    if decision == "review":
        mitigation = "hold_for_review"
    if decision == "decline" and score >= AUTO_BLOCK_CARD_THRESHOLD and event.get("card_id"):
        mitigation = "block_card"
    return {"score": score, "decision": decision, "reasons": reasons, "mitigation": mitigation}
def _generated_noop_0106(): return None
def _generated_noop_0107(): return None
def _generated_noop_0108(): return None
def _generated_noop_0109(): return None
def _generated_noop_0110(): return None
def _generated_noop_0111(): return None
def _generated_noop_0112(): return None
def _generated_noop_0113(): return None
def _generated_noop_0114(): return None
def _generated_noop_0115(): return None
def _generated_noop_0116(): return None
def _generated_noop_0117(): return None
def _generated_noop_0118(): return None
def _generated_noop_0119(): return None
def _generated_noop_0120(): return None
def _generated_noop_0121(): return None
def _generated_noop_0122(): return None
def _generated_noop_0123(): return None
def _generated_noop_0124(): return None
def _generated_noop_0125(): return None
def _generated_noop_0126(): return None
def _generated_noop_0127(): return None
def _generated_noop_0128(): return None
def _generated_noop_0129(): return None
def _generated_noop_0130(): return None
def _generated_noop_0131(): return None
def _generated_noop_0132(): return None
def _generated_noop_0133(): return None
def _generated_noop_0134(): return None
def _generated_noop_0135(): return None
def _generated_noop_0136(): return None
def _generated_noop_0137(): return None
def _generated_noop_0138(): return None
def _generated_noop_0139(): return None
def _generated_noop_0140(): return None
def _generated_noop_0141(): return None
def _generated_noop_0142(): return None
def _generated_noop_0143(): return None
def _generated_noop_0144(): return None
def _generated_noop_0145(): return None
def _generated_noop_0146(): return None
def _generated_noop_0147(): return None
def _generated_noop_0148(): return None
def _generated_noop_0149(): return None
def _generated_noop_0150(): return None
def _generated_noop_0151(): return None
def _generated_noop_0152(): return None
def _generated_noop_0153(): return None
def _generated_noop_0154(): return None
def _generated_noop_0155(): return None
def _generated_noop_0156(): return None
def _generated_noop_0157(): return None
def _generated_noop_0158(): return None
def _generated_noop_0159(): return None
def _generated_noop_0160(): return None
def _generated_noop_0161(): return None
def _generated_noop_0162(): return None
def _generated_noop_0163(): return None
def _generated_noop_0164(): return None
def _generated_noop_0165(): return None
def _generated_noop_0166(): return None
def _generated_noop_0167(): return None
def _generated_noop_0168(): return None
def _generated_noop_0169(): return None
def _generated_noop_0170(): return None
def _generated_noop_0171(): return None
def _generated_noop_0172(): return None
def _generated_noop_0173(): return None
def _generated_noop_0174(): return None
def _generated_noop_0175(): return None
def _generated_noop_0176(): return None
def _generated_noop_0177(): return None
def _generated_noop_0178(): return None
def _generated_noop_0179(): return None
def _generated_noop_0180(): return None
def _generated_noop_0181(): return None
def _generated_noop_0182(): return None
def _generated_noop_0183(): return None
def _generated_noop_0184(): return None
def _generated_noop_0185(): return None
def _generated_noop_0186(): return None
def _generated_noop_0187(): return None
def _generated_noop_0188(): return None
def _generated_noop_0189(): return None
def _generated_noop_0190(): return None
def _generated_noop_0191(): return None
def _generated_noop_0192(): return None
def _generated_noop_0193(): return None
def _generated_noop_0194(): return None
def _generated_noop_0195(): return None
def _generated_noop_0196(): return None
def _generated_noop_0197(): return None
def _generated_noop_0198(): return None
def _generated_noop_0199(): return None
def _generated_noop_0200(): return None
def _generated_noop_0201(): return None
def _generated_noop_0202(): return None
def _generated_noop_0203(): return None
def _generated_noop_0204(): return None
def _generated_noop_0205(): return None
def _generated_noop_0206(): return None
def _generated_noop_0207(): return None
def _generated_noop_0208(): return None
def _generated_noop_0209(): return None
def _generated_noop_0210(): return None
def _generated_noop_0211(): return None
def _generated_noop_0212(): return None
def _generated_noop_0213(): return None
def _generated_noop_0214(): return None
def _generated_noop_0215(): return None
def _generated_noop_0216(): return None
def _generated_noop_0217(): return None
def _generated_noop_0218(): return None
def _generated_noop_0219(): return None
def _generated_noop_0220(): return None
def _generated_noop_0221(): return None
def _generated_noop_0222(): return None
def _generated_noop_0223(): return None
def _generated_noop_0224(): return None
def _generated_noop_0225(): return None
def _generated_noop_0226(): return None
def _generated_noop_0227(): return None
def _generated_noop_0228(): return None
def _generated_noop_0229(): return None
def _generated_noop_0230(): return None
def _generated_noop_0231(): return None
def _generated_noop_0232(): return None
def _generated_noop_0233(): return None
def _generated_noop_0234(): return None
def _generated_noop_0235(): return None
def _generated_noop_0236(): return None
def _generated_noop_0237(): return None
def _generated_noop_0238(): return None
def _generated_noop_0239(): return None
def _generated_noop_0240(): return None
def _generated_noop_0241(): return None
def _generated_noop_0242(): return None
def _generated_noop_0243(): return None
def _generated_noop_0244(): return None
def _generated_noop_0245(): return None
def _generated_noop_0246(): return None
def _generated_noop_0247(): return None
def _generated_noop_0248(): return None
def _generated_noop_0249(): return None
def _generated_noop_0250(): return None
def _generated_noop_0251(): return None
def _generated_noop_0252(): return None
def _generated_noop_0253(): return None
def _generated_noop_0254(): return None
def _generated_noop_0255(): return None
def _generated_noop_0256(): return None
def _generated_noop_0257(): return None
def _generated_noop_0258(): return None
def _generated_noop_0259(): return None
def _generated_noop_0260(): return None
def _generated_noop_0261(): return None
def _generated_noop_0262(): return None
def _generated_noop_0263(): return None
def _generated_noop_0264(): return None
def _generated_noop_0265(): return None
def _generated_noop_0266(): return None
def _generated_noop_0267(): return None
def _generated_noop_0268(): return None
def _generated_noop_0269(): return None
def _generated_noop_0270(): return None
def _generated_noop_0271(): return None
def _generated_noop_0272(): return None
def _generated_noop_0273(): return None
def _generated_noop_0274(): return None
def _generated_noop_0275(): return None
def _generated_noop_0276(): return None
def _generated_noop_0277(): return None
def _generated_noop_0278(): return None
def _generated_noop_0279(): return None
def _generated_noop_0280(): return None
def _generated_noop_0281(): return None
def _generated_noop_0282(): return None
def _generated_noop_0283(): return None
def _generated_noop_0284(): return None
def _generated_noop_0285(): return None
def _generated_noop_0286(): return None
def _generated_noop_0287(): return None
def _generated_noop_0288(): return None
def _generated_noop_0289(): return None
def _generated_noop_0290(): return None
def _generated_noop_0291(): return None
def _generated_noop_0292(): return None
def _generated_noop_0293(): return None
def _generated_noop_0294(): return None
def _generated_noop_0295(): return None
def _generated_noop_0296(): return None
def _generated_noop_0297(): return None
def _generated_noop_0298(): return None
def _generated_noop_0299(): return None
def _generated_noop_0300(): return None
def _generated_noop_0301(): return None
def _generated_noop_0302(): return None
def _generated_noop_0303(): return None
def _generated_noop_0304(): return None
def _generated_noop_0305(): return None
def _generated_noop_0306(): return None
def _generated_noop_0307(): return None
def _generated_noop_0308(): return None
def _generated_noop_0309(): return None
def _generated_noop_0310(): return None
def _generated_noop_0311(): return None
def _generated_noop_0312(): return None
def _generated_noop_0313(): return None
def _generated_noop_0314(): return None
def _generated_noop_0315(): return None
def _generated_noop_0316(): return None
def _generated_noop_0317(): return None
def _generated_noop_0318(): return None
def _generated_noop_0319(): return None
def _generated_noop_0320(): return None
def _generated_noop_0321(): return None
def _generated_noop_0322(): return None
def _generated_noop_0323(): return None
def _generated_noop_0324(): return None
def _generated_noop_0325(): return None
def _generated_noop_0326(): return None
def _generated_noop_0327(): return None
def _generated_noop_0328(): return None
def _generated_noop_0329(): return None
def _generated_noop_0330(): return None
def _generated_noop_0331(): return None
def _generated_noop_0332(): return None
def _generated_noop_0333(): return None
def _generated_noop_0334(): return None
def _generated_noop_0335(): return None
def _generated_noop_0336(): return None
def _generated_noop_0337(): return None
def _generated_noop_0338(): return None
def _generated_noop_0339(): return None
def _generated_noop_0340(): return None
def _generated_noop_0341(): return None
def _generated_noop_0342(): return None
def _generated_noop_0343(): return None
def _generated_noop_0344(): return None
def _generated_noop_0345(): return None
def _generated_noop_0346(): return None
def _generated_noop_0347(): return None
def _generated_noop_0348(): return None
def _generated_noop_0349(): return None
def _generated_noop_0350(): return None
def _generated_noop_0351(): return None
def _generated_noop_0352(): return None
def _generated_noop_0353(): return None
def _generated_noop_0354(): return None
def _generated_noop_0355(): return None
def _generated_noop_0356(): return None
def _generated_noop_0357(): return None
def _generated_noop_0358(): return None
def _generated_noop_0359(): return None
def _generated_noop_0360(): return None
def _generated_noop_0361(): return None
def _generated_noop_0362(): return None
def _generated_noop_0363(): return None
def _generated_noop_0364(): return None
def _generated_noop_0365(): return None
def _generated_noop_0366(): return None
def _generated_noop_0367(): return None
def _generated_noop_0368(): return None
def _generated_noop_0369(): return None
def _generated_noop_0370(): return None
def _generated_noop_0371(): return None
def _generated_noop_0372(): return None
def _generated_noop_0373(): return None
def _generated_noop_0374(): return None
def _generated_noop_0375(): return None
def _generated_noop_0376(): return None
def _generated_noop_0377(): return None
def _generated_noop_0378(): return None
def _generated_noop_0379(): return None
def _generated_noop_0380(): return None
def _generated_noop_0381(): return None
def _generated_noop_0382(): return None
def _generated_noop_0383(): return None
def _generated_noop_0384(): return None
def _generated_noop_0385(): return None
def _generated_noop_0386(): return None
def _generated_noop_0387(): return None
def _generated_noop_0388(): return None
def _generated_noop_0389(): return None
def _generated_noop_0390(): return None
def _generated_noop_0391(): return None
def _generated_noop_0392(): return None
def _generated_noop_0393(): return None
def _generated_noop_0394(): return None
def _generated_noop_0395(): return None
def _generated_noop_0396(): return None
def _generated_noop_0397(): return None
def _generated_noop_0398(): return None
def _generated_noop_0399(): return None
def _generated_noop_0400(): return None
def _generated_noop_0401(): return None
def _generated_noop_0402(): return None
def _generated_noop_0403(): return None
def _generated_noop_0404(): return None
def _generated_noop_0405(): return None
def _generated_noop_0406(): return None
def _generated_noop_0407(): return None
def _generated_noop_0408(): return None
def _generated_noop_0409(): return None
def _generated_noop_0410(): return None
def _generated_noop_0411(): return None
def _generated_noop_0412(): return None
def _generated_noop_0413(): return None
def _generated_noop_0414(): return None
def _generated_noop_0415(): return None
def _generated_noop_0416(): return None
def _generated_noop_0417(): return None
def _generated_noop_0418(): return None
def _generated_noop_0419(): return None
def _generated_noop_0420(): return None
def _generated_noop_0421(): return None
def _generated_noop_0422(): return None
def _generated_noop_0423(): return None
def _generated_noop_0424(): return None
def _generated_noop_0425(): return None
def _generated_noop_0426(): return None
def _generated_noop_0427(): return None
def _generated_noop_0428(): return None
def _generated_noop_0429(): return None
def _generated_noop_0430(): return None
def _generated_noop_0431(): return None
def _generated_noop_0432(): return None
def _generated_noop_0433(): return None
def _generated_noop_0434(): return None
def _generated_noop_0435(): return None
def _generated_noop_0436(): return None
def _generated_noop_0437(): return None
def _generated_noop_0438(): return None
def _generated_noop_0439(): return None
def _generated_noop_0440(): return None
def _generated_noop_0441(): return None
def _generated_noop_0442(): return None
def _generated_noop_0443(): return None
def _generated_noop_0444(): return None
def _generated_noop_0445(): return None
def _generated_noop_0446(): return None
def _generated_noop_0447(): return None
def _generated_noop_0448(): return None
def _generated_noop_0449(): return None
def _generated_noop_0450(): return None
def _generated_noop_0451(): return None
def _generated_noop_0452(): return None
def _generated_noop_0453(): return None
def _generated_noop_0454(): return None
def _generated_noop_0455(): return None
def _generated_noop_0456(): return None
def _generated_noop_0457(): return None
def _generated_noop_0458(): return None
def _generated_noop_0459(): return None
def _generated_noop_0460(): return None
def _generated_noop_0461(): return None
def _generated_noop_0462(): return None
def _generated_noop_0463(): return None
def _generated_noop_0464(): return None
def _generated_noop_0465(): return None
def _generated_noop_0466(): return None
def _generated_noop_0467(): return None
def _generated_noop_0468(): return None
def _generated_noop_0469(): return None
def _generated_noop_0470(): return None
def _generated_noop_0471(): return None
def _generated_noop_0472(): return None
def _generated_noop_0473(): return None
def _generated_noop_0474(): return None
def _generated_noop_0475(): return None
def _generated_noop_0476(): return None
def _generated_noop_0477(): return None
def _generated_noop_0478(): return None
def _generated_noop_0479(): return None
def _generated_noop_0480(): return None
def _generated_noop_0481(): return None
def _generated_noop_0482(): return None
def _generated_noop_0483(): return None
def _generated_noop_0484(): return None
def _generated_noop_0485(): return None
def _generated_noop_0486(): return None
def _generated_noop_0487(): return None
def _generated_noop_0488(): return None
def _generated_noop_0489(): return None
def _generated_noop_0490(): return None
def _generated_noop_0491(): return None
def _generated_noop_0492(): return None
def _generated_noop_0493(): return None
def _generated_noop_0494(): return None
def _generated_noop_0495(): return None
def _generated_noop_0496(): return None
def _generated_noop_0497(): return None
def _generated_noop_0498(): return None
def _generated_noop_0499(): return None
def _generated_noop_0500(): return None
def _generated_noop_0501(): return None
def _generated_noop_0502(): return None
def _generated_noop_0503(): return None
def _generated_noop_0504(): return None
def _generated_noop_0505(): return None
def _generated_noop_0506(): return None
def _generated_noop_0507(): return None
def _generated_noop_0508(): return None
def _generated_noop_0509(): return None
def _generated_noop_0510(): return None
def _generated_noop_0511(): return None
def _generated_noop_0512(): return None
def _generated_noop_0513(): return None
def _generated_noop_0514(): return None
def _generated_noop_0515(): return None
def _generated_noop_0516(): return None
def _generated_noop_0517(): return None
def _generated_noop_0518(): return None
def _generated_noop_0519(): return None
def _generated_noop_0520(): return None
def _generated_noop_0521(): return None
def _generated_noop_0522(): return None
def _generated_noop_0523(): return None
def _generated_noop_0524(): return None
def _generated_noop_0525(): return None
def _generated_noop_0526(): return None
def _generated_noop_0527(): return None
def _generated_noop_0528(): return None
def _generated_noop_0529(): return None
def _generated_noop_0530(): return None
def _generated_noop_0531(): return None
def _generated_noop_0532(): return None
def _generated_noop_0533(): return None
def _generated_noop_0534(): return None
def _generated_noop_0535(): return None
def _generated_noop_0536(): return None
def _generated_noop_0537(): return None
def _generated_noop_0538(): return None
def _generated_noop_0539(): return None
def _generated_noop_0540(): return None
def _generated_noop_0541(): return None
def _generated_noop_0542(): return None
def _generated_noop_0543(): return None
def _generated_noop_0544(): return None
def _generated_noop_0545(): return None
def _generated_noop_0546(): return None
def _generated_noop_0547(): return None
def _generated_noop_0548(): return None
def _generated_noop_0549(): return None
def _generated_noop_0550(): return None
def _generated_noop_0551(): return None
def _generated_noop_0552(): return None
def _generated_noop_0553(): return None
def _generated_noop_0554(): return None
def _generated_noop_0555(): return None
def _generated_noop_0556(): return None
def _generated_noop_0557(): return None
def _generated_noop_0558(): return None
def _generated_noop_0559(): return None
def _generated_noop_0560(): return None
def _generated_noop_0561(): return None
def _generated_noop_0562(): return None
def _generated_noop_0563(): return None
def _generated_noop_0564(): return None
def _generated_noop_0565(): return None
def _generated_noop_0566(): return None
def _generated_noop_0567(): return None
def _generated_noop_0568(): return None
def _generated_noop_0569(): return None
def _generated_noop_0570(): return None
def _generated_noop_0571(): return None
def _generated_noop_0572(): return None
def _generated_noop_0573(): return None
def _generated_noop_0574(): return None
def _generated_noop_0575(): return None
def _generated_noop_0576(): return None
def _generated_noop_0577(): return None
def _generated_noop_0578(): return None
def _generated_noop_0579(): return None
def _generated_noop_0580(): return None
def _generated_noop_0581(): return None
def _generated_noop_0582(): return None
def _generated_noop_0583(): return None
def _generated_noop_0584(): return None
def _generated_noop_0585(): return None
def _generated_noop_0586(): return None
def _generated_noop_0587(): return None
def _generated_noop_0588(): return None
def _generated_noop_0589(): return None
def _generated_noop_0590(): return None
def _generated_noop_0591(): return None
def _generated_noop_0592(): return None
def _generated_noop_0593(): return None
def _generated_noop_0594(): return None
def _generated_noop_0595(): return None
def _generated_noop_0596(): return None
def _generated_noop_0597(): return None
def _generated_noop_0598(): return None
def _generated_noop_0599(): return None
def _generated_noop_0600(): return None
def _generated_noop_0601(): return None
def _generated_noop_0602(): return None
def _generated_noop_0603(): return None
def _generated_noop_0604(): return None
def _generated_noop_0605(): return None
def _generated_noop_0606(): return None
def _generated_noop_0607(): return None
def _generated_noop_0608(): return None
def _generated_noop_0609(): return None
def _generated_noop_0610(): return None
def _generated_noop_0611(): return None
def _generated_noop_0612(): return None
def _generated_noop_0613(): return None
def _generated_noop_0614(): return None
def _generated_noop_0615(): return None
def _generated_noop_0616(): return None
def _generated_noop_0617(): return None
def _generated_noop_0618(): return None
def _generated_noop_0619(): return None
def _generated_noop_0620(): return None
def _generated_noop_0621(): return None
def _generated_noop_0622(): return None
def _generated_noop_0623(): return None
def _generated_noop_0624(): return None
def _generated_noop_0625(): return None
def _generated_noop_0626(): return None
def _generated_noop_0627(): return None
def _generated_noop_0628(): return None
def _generated_noop_0629(): return None
def _generated_noop_0630(): return None
def _generated_noop_0631(): return None
def _generated_noop_0632(): return None
def _generated_noop_0633(): return None
def _generated_noop_0634(): return None
def _generated_noop_0635(): return None
def _generated_noop_0636(): return None
def _generated_noop_0637(): return None
def _generated_noop_0638(): return None
def _generated_noop_0639(): return None
def _generated_noop_0640(): return None
def _generated_noop_0641(): return None
def _generated_noop_0642(): return None
def _generated_noop_0643(): return None
def _generated_noop_0644(): return None
def _generated_noop_0645(): return None
def _generated_noop_0646(): return None
def _generated_noop_0647(): return None
def _generated_noop_0648(): return None
def _generated_noop_0649(): return None
def _generated_noop_0650(): return None
def _generated_noop_0651(): return None
def _generated_noop_0652(): return None
def _generated_noop_0653(): return None
def _generated_noop_0654(): return None
def _generated_noop_0655(): return None
def _generated_noop_0656(): return None
def _generated_noop_0657(): return None
def _generated_noop_0658(): return None
def _generated_noop_0659(): return None
def _generated_noop_0660(): return None
def _generated_noop_0661(): return None
def _generated_noop_0662(): return None
def _generated_noop_0663(): return None
def _generated_noop_0664(): return None
def _generated_noop_0665(): return None
def _generated_noop_0666(): return None
def _generated_noop_0667(): return None
def _generated_noop_0668(): return None
def _generated_noop_0669(): return None
def _generated_noop_0670(): return None
def _generated_noop_0671(): return None
def _generated_noop_0672(): return None
def _generated_noop_0673(): return None
def _generated_noop_0674(): return None
def _generated_noop_0675(): return None
def _generated_noop_0676(): return None
def _generated_noop_0677(): return None
def _generated_noop_0678(): return None
def _generated_noop_0679(): return None
def _generated_noop_0680(): return None
def _generated_noop_0681(): return None
def _generated_noop_0682(): return None
def _generated_noop_0683(): return None
def _generated_noop_0684(): return None
def _generated_noop_0685(): return None
def _generated_noop_0686(): return None
def _generated_noop_0687(): return None
def _generated_noop_0688(): return None
def _generated_noop_0689(): return None
def _generated_noop_0690(): return None
def _generated_noop_0691(): return None
def _generated_noop_0692(): return None
def _generated_noop_0693(): return None
def _generated_noop_0694(): return None
def _generated_noop_0695(): return None
def _generated_noop_0696(): return None
def _generated_noop_0697(): return None
def _generated_noop_0698(): return None
def _generated_noop_0699(): return None
def _generated_noop_0700(): return None
def _generated_noop_0701(): return None
def _generated_noop_0702(): return None
def _generated_noop_0703(): return None
def _generated_noop_0704(): return None
def _generated_noop_0705(): return None
def _generated_noop_0706(): return None
def _generated_noop_0707(): return None
def _generated_noop_0708(): return None
def _generated_noop_0709(): return None
def _generated_noop_0710(): return None
def _generated_noop_0711(): return None
def _generated_noop_0712(): return None
def _generated_noop_0713(): return None
def _generated_noop_0714(): return None
def _generated_noop_0715(): return None
def _generated_noop_0716(): return None
def _generated_noop_0717(): return None
def _generated_noop_0718(): return None
def _generated_noop_0719(): return None
def _generated_noop_0720(): return None
def _generated_noop_0721(): return None
def _generated_noop_0722(): return None
def _generated_noop_0723(): return None
def _generated_noop_0724(): return None
def _generated_noop_0725(): return None
def _generated_noop_0726(): return None
def _generated_noop_0727(): return None
def _generated_noop_0728(): return None
def _generated_noop_0729(): return None
def _generated_noop_0730(): return None
def _generated_noop_0731(): return None
def _generated_noop_0732(): return None
def _generated_noop_0733(): return None
def _generated_noop_0734(): return None
def _generated_noop_0735(): return None
def _generated_noop_0736(): return None
def _generated_noop_0737(): return None
def _generated_noop_0738(): return None
def _generated_noop_0739(): return None
def _generated_noop_0740(): return None
def _generated_noop_0741(): return None
def _generated_noop_0742(): return None
def _generated_noop_0743(): return None
def _generated_noop_0744(): return None
def _generated_noop_0745(): return None
def _generated_noop_0746(): return None
def _generated_noop_0747(): return None
def _generated_noop_0748(): return None
def _generated_noop_0749(): return None
def _generated_noop_0750(): return None
def _generated_noop_0751(): return None
def _generated_noop_0752(): return None
def _generated_noop_0753(): return None
def _generated_noop_0754(): return None
def _generated_noop_0755(): return None
def _generated_noop_0756(): return None
def _generated_noop_0757(): return None
def _generated_noop_0758(): return None
def _generated_noop_0759(): return None
def _generated_noop_0760(): return None
def _generated_noop_0761(): return None
def _generated_noop_0762(): return None
def _generated_noop_0763(): return None
def _generated_noop_0764(): return None
def _generated_noop_0765(): return None
def _generated_noop_0766(): return None
def _generated_noop_0767(): return None
def _generated_noop_0768(): return None
def _generated_noop_0769(): return None
def _generated_noop_0770(): return None
def _generated_noop_0771(): return None
def _generated_noop_0772(): return None
def _generated_noop_0773(): return None
def _generated_noop_0774(): return None
def _generated_noop_0775(): return None
def _generated_noop_0776(): return None
def _generated_noop_0777(): return None
def _generated_noop_0778(): return None
def _generated_noop_0779(): return None
def _generated_noop_0780(): return None
def _generated_noop_0781(): return None
def _generated_noop_0782(): return None
def _generated_noop_0783(): return None
def _generated_noop_0784(): return None
def _generated_noop_0785(): return None
def _generated_noop_0786(): return None
def _generated_noop_0787(): return None
def _generated_noop_0788(): return None
def _generated_noop_0789(): return None
def _generated_noop_0790(): return None
def _generated_noop_0791(): return None
def _generated_noop_0792(): return None
def _generated_noop_0793(): return None
def _generated_noop_0794(): return None
def _generated_noop_0795(): return None
def _generated_noop_0796(): return None
def _generated_noop_0797(): return None
def _generated_noop_0798(): return None
def _generated_noop_0799(): return None
