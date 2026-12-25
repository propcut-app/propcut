# Help form: owner setup

The **Need help?** form on the home page sends each message to the server running on your computer. The server does two things:

1. **Always** saves the message to `~/PropCut-Video/help/help_messages.jsonl` (one JSON line per message: time, name, email, message).
2. **Also emails it to you** when `~/PropCut-Video/help/smtp.json` exists. The email's Reply-To is the visitor's address, so you answer with the Reply button.

If email is not configured, or sending fails, the message is still saved and the visitor still sees the thank-you note.

## Set up email (Gmail)

1. Turn on 2-Step Verification: <https://myaccount.google.com/security>.
2. Create an app password named `PropCut`: <https://myaccount.google.com/apppasswords>. Copy the 16 letters (shown once).
3. Create `~/PropCut-Video/help/smtp.json`:

       {
         "host": "smtp.gmail.com",
         "port": 465,
         "user": "you@gmail.com",
         "password": "YOUR-16-LETTER-APP-PASSWORD",
         "to": "you@gmail.com"
       }

4. No restart is needed: the file is read on every message.

To revoke access, delete the `PropCut` app password on the same Google page.

## Security notes

- `smtp.json` lives outside the plugin folder and is **never** part of the repository. Do not commit it or paste the app password into chat or issues.
- The server only listens on `127.0.0.1`.
- Limits: a message must have a name, a valid email and at least 5 characters; at most 3,000 characters; the request body at most 20 KB. A hidden field catches simple bots.

## Limits

The form works while the page is served by the local PropCut server. If you host the landing page publicly, the `/help` endpoint and SMTP settings must exist on that host.

## Test it

```powershell
curl.exe -X POST http://127.0.0.1:<port>/help -H "Content-Type: application/json" -d "{\"name\":\"Test\",\"email\":\"you@example.com\",\"message\":\"Hello\"}"
```

The answer is `{"ok": true, "emailed": true}` when the email was sent, and `"emailed": false` with a short `note` when only saved. Delete the test line from `help_messages.jsonl` afterwards.
