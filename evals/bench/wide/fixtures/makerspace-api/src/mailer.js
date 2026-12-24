const ENDPOINT = "https://mail.example.org/v1/messages";

async function send(to, subject) {
  const reply = await fetch(ENDPOINT, {
    method: "POST",
    redirect: "error",
    signal: AbortSignal.timeout(5000),
    headers: { Authorization: `Bearer ${process.env.MAIL_TOKEN}`, "Content-Type": "application/json" },
    body: JSON.stringify({ to, subject }),
  });
  if (!reply.ok) throw new Error("mail rejected");
}

module.exports = { send };
