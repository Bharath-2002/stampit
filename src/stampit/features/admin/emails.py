"""Email content for admin actions. Kept separate so copy is easy to tweak."""

from stampit.entities import User


def welcome_email(user: User, frontend_url: str) -> tuple[str, str, str]:
    """Return (subject, html, text) for the waitlist-approved email."""
    name = user.display_name or "there"
    subject = "You're in — welcome to the Stampit family 🎉"
    text = (
        f"Hi {name},\n\n"
        "Great news — your Stampit waitlist request has been approved!\n"
        "You can now set up your profile and start making stamps.\n\n"
        f"Jump in: {frontend_url}\n\n"
        "— The Stampit team"
    )
    html = f"""\
<div style="font-family:system-ui,Segoe UI,Roboto,sans-serif;max-width:480px;margin:auto">
  <h2 style="margin:0 0 12px">Welcome to the Stampit family 🎉</h2>
  <p>Hi {name},</p>
  <p>Great news — your waitlist request has been <b>approved</b>. You can now
     set a username, add a profile picture, and start making stamps.</p>
  <p style="margin:24px 0">
    <a href="{frontend_url}" style="background:#1c2a5a;color:#fff;padding:12px 20px;
       border-radius:8px;text-decoration:none">Open Stampit</a>
  </p>
  <p style="color:#888;font-size:13px">— The Stampit team</p>
</div>"""
    return subject, html, text
