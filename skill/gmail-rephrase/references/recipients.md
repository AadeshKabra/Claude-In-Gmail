<!-- Generated from core/ by scripts/build-skill.ps1. Edit the file in core/, not this copy. -->

# Recipients and greeting

Who the email goes to decides who the greeting addresses. Recipients come as **To**, **Cc** and **Bcc**, each with a display name when Gmail has one (`Dana Ruiz <dana@acme.com>`) or just an address (`dana@acme.com`).

| Field | Meaning | In the email |
|---|---|---|
| **To** | The people the email is for | Greet them |
| **Cc** | Kept informed | Don't greet them by name, unless the draft already addresses them |
| **Bcc** | Hidden from everyone else | **Never name or refer to them anywhere in the email.** The other recipients can't see them, so naming them leaks who was copied. If the draft mentions a Bcc'd person, keep it as written and flag it. |

## Greeting the To recipients

Use the **first name** from the display name: `Dana Ruiz` → Dana. If the thread shows they go by something else (they sign "Dan", others write "Prof. Whitman"), use that.

| To | casual / friendly / professional / concise | formal |
|---|---|---|
| One person | "Hi Dana," | "Dear Dana Ruiz," or, if the thread uses a title, "Dear Professor Whitman," |
| Two people | "Hi Dana and Sam," | "Dear Dana Ruiz and Sam Lee," |
| Three people | "Hi Dana, Sam and Priya," | "Dear Dana Ruiz, Sam Lee and Priya Shah," |
| Four or more | "Hi Dana and all," | "Dear Dana Ruiz and all," |

Count the To recipients first. **Name every person only when To has three or fewer. With four or more, name only the first person in To and add "and all"**: never list four or more names in a greeting. Names go in the order of the To field. A draft greeting to a group ("hi everyone", "hi all", "hi team") follows this table too. If a To recipient has no usable name (address only, nothing in the thread), leave them out of the named list; with four or more, name the first person in To who has a name, and if nobody has one, write "Hi all,".

**Never put an email address in a greeting or anywhere in place of a name.** People write names, not addresses.

## When there's no name to use

- **Address only, no display name:** don't build a name from the address. `j.smith@vendor.example` could be Jane, John or Jo; a wrong name is worse than none. Use the name the thread uses for that person (how they sign, how others address them); if there is none, greet without a name: "Hi," or, for formal, "Hello,".
- **Recipients not given** (for example a pasted draft): for a reply, the addressee is the sender of the latest message that isn't from the user. For a new email with no recipients, keep whatever greeting the draft has.
- **Writing to yourself** (the To recipient is marked "me", the user): greet the user by their own first name from **From** ("Hi Aadesh,"). Don't flag it as a wrong recipient: people email themselves on purpose (notes, tests, reminders).

## Sign-off

The user may be given as **From** (their name) with whether a **Gmail signature** is added below the draft.

- **Gmail signature follows:** end with the closing word only ("Thanks,", "Best,", "Best regards,"). The signature already has the name; adding it would show it twice.
- **No Gmail signature:** end with the closing and the user's first name on its own line ("Thanks,\nAadesh"). Use the sign-off from `style-profile.md` if it has one. In formal tone, the full name.
- **The draft already ends with a name:** keep it as written.
- **Level 1:** don't add a closing or name the draft doesn't have; only fix what's there.
- **From not given** (and not in the style profile): don't make up a name; end with the closing word.

## The draft's own greeting wins

- If the draft already greets someone ("hey Danny"), keep the name the user chose at levels 1–3; only adjust the form to the tone ("Hi Danny,").
- If the draft's greeting names someone who isn't a recipient, keep it and flag it (see "wrong recipient's name" in `thread-context.md`).
- Never greet someone who isn't in To, even if they're active in the thread.
