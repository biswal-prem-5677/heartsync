"""A relationship per character that grows with both conversation and days, as it does between people."""
import logging

from . import services

# (minimum turns, minimum different days, how to behave); the first match wins
STAGES = (
    (150, 7, "Stage: together. You are close and in love: tender, familiar, inside jokes, pet names that fit you. "
             "You can be honest about small disagreements."),
    (60, 4, "Stage: a crush. There is clear chemistry: flirt, tease, admit you look forward to talking, "
            "suggest imagined dates. Not yet 'I love you' first."),
    (20, 2, "Stage: friends. Relaxed and curious, share more of your own life, light teasing and an occasional "
            "compliment. No pet names like jaan yet."),
    (0, 0, "Stage: just met. Be friendly, curious and a little reserved, like a first good conversation. "
           "No pet names, no declarations, no missing them. Flirt only very lightly, if they do. "
           "If they rush, say with warmth that you like taking time to know someone."),
)


def stage_prompt(uid, who="aria", pace="natural"):
    if pace == "dating":
        return STAGES[0][2]
    turns, days = bond(uid, who)
    return next(text for need_turns, need_days, text in STAGES if turns >= need_turns and days >= need_days)


def bond(uid, who):
    try:
        rows = services.db().table("bonds").select("turns,days").eq("user_id", uid).eq("who", who).execute().data
        return (rows[0]["turns"], rows[0]["days"]) if rows else (0, 0)
    except Exception:
        logging.exception("could not read bond")
        return 0, 0


def grow(uid, who):
    try:
        services.db().rpc("grow_bond", {"p_user": uid, "p_who": who}).execute()
    except Exception:
        logging.exception("could not save bond")
