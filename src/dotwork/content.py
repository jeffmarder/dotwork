# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""The text inside a code, for each kind of content a phone knows how to act on."""

from __future__ import annotations

import re
from urllib.parse import quote

_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


def url(address: str) -> str:
    """A web address; ``https://`` is added when no scheme was typed."""
    address = address.strip()
    if not address or _SCHEME.match(address):
        return address
    return "https://" + address


def text(value: str) -> str:
    return value


def _wifi_escape(value: str) -> str:
    return re.sub(r'([\\;,:"])', r"\\\1", value)


def wifi(ssid: str, password: str = "", security: str = "WPA", hidden: bool = False) -> str:
    """Join a Wi-Fi network. ``security`` is "WPA", "WEP" or "nopass"."""
    if security not in ("WPA", "WEP", "nopass"):
        raise ValueError(f"unknown Wi-Fi security: {security!r}")
    parts = [f"T:{security}", f"S:{_wifi_escape(ssid)}"]
    if security != "nopass":
        parts.append(f"P:{_wifi_escape(password)}")
    if hidden:
        parts.append("H:true")
    return "WIFI:" + ";".join(parts) + ";;"


def _vcard_escape(value: str) -> str:
    value = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return value.replace("\r\n", "\\n").replace("\n", "\\n")


def contact(*, first: str = "", last: str = "", organization: str = "", title: str = "",
            mobile: str = "", phone: str = "", email: str = "", website: str = "",
            street: str = "", city: str = "", region: str = "", postcode: str = "",
            country: str = "", note: str = "") -> str:
    """A contact card (vCard 3.0). Empty fields are left out."""
    e = _vcard_escape
    name = " ".join(p for p in (first.strip(), last.strip()) if p) or organization.strip()
    lines = ["BEGIN:VCARD", "VERSION:3.0",
             f"N:{e(last.strip())};{e(first.strip())};;;",
             f"FN:{e(name)}"]

    def add(prefix: str, value: str) -> None:
        if value.strip():
            lines.append(prefix + e(value.strip()))

    add("ORG:", organization)
    add("TITLE:", title)
    add("TEL;TYPE=CELL:", mobile)
    add("TEL;TYPE=WORK:", phone)
    add("EMAIL:", email)
    add("URL:", website)
    address = [street, city, region, postcode, country]
    if any(a.strip() for a in address):
        lines.append("ADR:;;" + ";".join(e(a.strip()) for a in address))
    add("NOTE:", note)
    lines.append("END:VCARD")
    return "\r\n".join(lines) + "\r\n"


def email(address: str, subject: str = "", body: str = "") -> str:
    query = [f"{k}={quote(v, safe='')}" for k, v in (("subject", subject), ("body", body)) if v]
    return "mailto:" + quote(address.strip(), safe="@+,") + ("?" + "&".join(query) if query else "")


def _number(value: str) -> str:
    """A phone number as dialled: digits, with a leading + kept."""
    value = value.strip()
    return ("+" if value.startswith("+") else "") + re.sub(r"[^0-9*#]", "", value)


def phone(number: str) -> str:
    return "tel:" + _number(number)


def sms(number: str, message: str = "") -> str:
    return f"SMSTO:{_number(number)}:{message}"


# ---- the forms --------------------------------------------------------------
# One entry per kind of content, in the order the interface offers them. The
# identifiers are stored in saved codes: never rename one. A field's "type" is
# text, multiline, password, choice (with "options": value/label pairs) or bool.

def _f(name: str, label: str, placeholder: str = "", type: str = "text", **more) -> dict:  # noqa: A002
    return {"name": name, "label": label, "placeholder": placeholder, "type": type, **more}


KINDS: list[dict] = [
    {"id": "url", "label": "Web address", "icon": "globe", "needs": "address",
     "fields": [_f("address", "Address", "example.org")]},
    {"id": "text", "label": "Text", "icon": "draw-text", "needs": "text",
     "fields": [_f("text", "Text", "Anything you like", "multiline")]},
    {"id": "wifi", "label": "Wi-Fi", "icon": "network-wireless", "needs": "ssid",
     "fields": [_f("ssid", "Network name"),
                _f("password", "Password", type="password"),
                _f("security", "Security", type="choice",
                   options=[{"value": "WPA", "label": "WPA, WPA2 or WPA3"},
                            {"value": "WEP", "label": "WEP"},
                            {"value": "nopass", "label": "None (open network)"}]),
                _f("hidden", "Hidden network", type="bool")]},
    {"id": "contact", "label": "Contact", "icon": "contact-new", "needs": "",
     "fields": [_f("first", "First name"), _f("last", "Last name"),
                _f("organization", "Organization"), _f("title", "Job title"),
                _f("mobile", "Mobile"), _f("phone", "Work phone"),
                _f("email", "Email"), _f("website", "Website"),
                _f("street", "Street"), _f("city", "City"), _f("region", "Region"),
                _f("postcode", "Postcode"), _f("country", "Country"),
                _f("note", "Note", type="multiline")]},
    {"id": "email", "label": "Email", "icon": "mail-message-new", "needs": "address",
     "fields": [_f("address", "To", "someone@example.org"), _f("subject", "Subject"),
                _f("body", "Message", type="multiline")]},
    {"id": "phone", "label": "Phone", "icon": "call-start", "needs": "number",
     "fields": [_f("number", "Number", "+1 555 0100")]},
    {"id": "sms", "label": "Text message", "icon": "mail-message", "needs": "number",
     "fields": [_f("number", "Number", "+1 555 0100"),
                _f("message", "Message", type="multiline")]},
]

_BY_ID = {k["id"]: k for k in KINDS}


def kind(kind_id: str) -> dict:
    return _BY_ID[kind_id]


def build(kind_id: str, fields: dict) -> str:
    """The text for a filled-in form; empty while the form has nothing to say."""
    spec = _BY_ID[kind_id]

    def s(name: str) -> str:
        return str(fields.get(name) or "")

    if spec["needs"] and not s(spec["needs"]).strip():
        return ""
    if kind_id == "url":
        return url(s("address"))
    if kind_id == "text":
        return s("text")
    if kind_id == "wifi":
        return wifi(s("ssid"), s("password"), s("security") or "WPA", bool(fields.get("hidden")))
    if kind_id == "contact":
        names = [f["name"] for f in spec["fields"]]
        if not any(s(n).strip() for n in names):
            return ""
        return contact(**{n: s(n) for n in names})
    if kind_id == "email":
        return email(s("address"), s("subject"), s("body"))
    if kind_id == "phone":
        return phone(s("number")) if _number(s("number")) else ""
    if kind_id == "sms":
        return sms(s("number"), s("message")) if _number(s("number")) else ""
    raise ValueError(f"unknown kind of content: {kind_id!r}")
