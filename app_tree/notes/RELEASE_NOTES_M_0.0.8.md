# M_0.0.8

- Newest window takes the project name. An older attachment of the same project is let go instead of the new one being refused. Cause: after a Zygote reboot the running portal still held the old window's link.
- The portal log says when an older window was replaced.
- Two open windows of one project: the one you focused last answers, because Zygote attaches again when a window gets the focus.
- Pin logged: command windows and shell tabs read variables fresh (handed off to Zygote).

Close the running portal and start it again after the Pull: a running portal keeps the old code.
