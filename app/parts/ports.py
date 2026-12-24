"""Who holds a port on this computer. Asked at start and on a button press, never on a timer."""
import http.client
import json
import os
import socket

NEIGHBOURS = 10                                            # how many ports from the configured one are looked at for other portals


def answer_of(host, port):
    """What the program on a port says to GET /zygote, as a dict; {} when it does not answer that."""
    link = http.client.HTTPConnection(host, port, timeout=1)
    try:
        link.request('GET', '/zygote')
        found = json.loads(link.getresponse().read().decode('utf-8'))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError, http.client.HTTPException):
        return {}
    finally:
        link.close()


def next_free(host, port, last):
    """The first free port from this one up to last; None when there is none."""
    return next((one for one in range(port, last + 1) if check(host, one)[0]), None)


def portal_of(host, base, own, chatbot):
    """The port of ANOTHER portal (from base upward) that serves this chatbot; None when there is none."""
    for one in range(base, base + NEIGHBOURS):
        if one != own and not check(host, one)[0]:
            found = answer_of(host, one)
            if found.get('portal') and found.get('chatbot') == chatbot:
                return one
    return None


def chatbots_taken(host, base, own):
    """{chatbot: port} of the OTHER portals running from base upward, asked now."""
    taken = {}
    for one in range(base, base + NEIGHBOURS):
        if one != own and not check(host, one)[0]:
            found = answer_of(host, one)
            if found.get('portal') and found.get('chatbot'):
                taken[found['chatbot']] = one
    return taken


def introduce(host, port, body):
    """POST /zygote/introduce to the portal on a port: its answer as a dict; {} when it does not take the call."""
    link = http.client.HTTPConnection(host, port, timeout=5)
    try:
        link.request('POST', '/zygote/introduce', body=json.dumps(body).encode('utf-8'), headers={'Content-Type': 'application/json'})
        answer = link.getresponse()
        found = json.loads(answer.read().decode('utf-8'))
        return found if answer.status == 200 and isinstance(found, dict) else {}
    except (OSError, ValueError, http.client.HTTPException):
        return {}
    finally:
        link.close()


def check(host, port):
    """(is it free, the words)."""
    probe = socket.socket()
    if os.name != 'nt':
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        probe.bind((host, port))
        return True, 'free'
    except OSError:
        pass
    finally:
        probe.close()
    answer = answer_of(host, port)
    if answer.get('portal'):
        return False, f'taken by another MCP Portal ({answer.get("version")}, started {answer.get("started")})'
    if answer.get('zygote'):
        return False, 'taken by a Zygote window\'s MCP server'
    return False, 'taken by another program'
