#!/usr/bin/env python3
"""
NumberQuery M14 - standalone query tool.
Usage:
    python number_query.py --phone 775879632
    python number_query.py --phone +967775879632 --utc-offset 2
    python number_query.py --phone 775879632 --utc-offset auto
    python number_query.py  # interactive
"""
import argparse
import base64
import gzip
import http.client
import json
import re
import secrets
import ssl
import sys
import time
import zlib
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import List, Optional, Tuple
from urllib.parse import urlsplit
import urllib.error
import urllib.request
import random


try:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad, unpad
except ImportError:
    print("ERROR: pip install pycryptodome", file=sys.stderr)
    sys.exit(1)

# ===================== CONFIG =====================

URL = "https://n4.masirahtv.store/api/arkamalyemenphone/2025/5/P/9/getnumberfefrefrt5tyrddyrtgrttygtgtgt/1?&&id2=null"

COMPANY_PREFIXES = {"77", "73", "71", "78", "70", "75", "79", "10"}
OUTER_CBC_SERVERS = {"n4", "n5", "n6", "n7", "m3", "m5", "m6", "m8", "m9"}

AUTH_H = "ForQw3q5IUlcZVN7YUInMoxWGiAhTZkbyMJSWEQWWeDXnWxR8L8e4OaAeirsUOKUVTyLjNHsFfTWPHONE"
AUTH_B = "WQdc93e7094-327b-4ff3-bf2e-c52f29a8277f"
UA_ANDROID = "Dalvik/2.1.0 (Linux; U; Android 7.1.2; SM-N975F Build/\u064eN2G48H)"
COOKIE = "csrftoken=74wEeG0TBlOdRqUGLDuVvJt3jPEzZBPY; _clck=1go9in%7C2%7Cfxb%7C0%7C2011; _clsk=ik0jf9%7C1751614102753%7C1%7C1%7Cq.clarity.ms%2Fcollect                          "

FINAL_CBC_KEY_0x4642e4 = b"S*r;SMyY/8.?RkPW"
FINAL_CBC_IV_0x464140 = b"E&v:m>a-3S)0#H=i"

SERVER_KEYS_TABLE: List[Tuple[str, bytes, bytes]] = [
    ("n0_resp_0x1d4c0", "{Q3©Ó+ÉxñWp¢\u00adÄ¢ámÄ78º".encode("utf-8"), b"F(-*8pO%@03UPw#U"),
    ("n0_req_0x1d4d8", b"W&8/=Q,-+&?<z0^@", b"{F.:1[3l%_o0*!]{}"),
    ("n1_resp_0x1d500", "Ä[C,©Ó?É/ñyp¢\u00adÄ¢á3ºE+".encode("utf-8"), b"n]*060O#d!>p9c.V"),
    ("n1_req_0x1d510", b"f*M%9Z^l1&<]MO&@", b"]]:,N=7l/?o0r![["),
    ("n2_resp_0x1d520", "©Ó?É/Ä[C,ñyp¢\u00adÄ¢á5ºY=".encode("utf-8"), b"^&+ogR:)5_{p9c.V"),
    ("n2_req_0x1d530", b"/&Do7Z+*1&<ouO=@", b"{}5,N=7l/Do0r!<>"),
    ("n3_resp_0x1d540", "/Ä[#}©Ó?Éñyp¢\u00adÄ¢á5ºg0".encode("utf-8"), b"@k+ogW.),_{p9c.V"),
    ("n3_req_0x1d550", b"%&DodC+*1X<ouO=@", b"{+5,N=3l/Do0r!<>"),
    ("n4_resp_0x1d560", b"0.#%^&@6FD>?}20s", b"%8+0jk?(]-]pje*V"),
    ("n4_req_0x1d570", b"1=SvZicPcwQRC<Sm", b"6WB/SM{3ePiWncY*"),
    ("n5_resp_0x1d580", b"W%W.y0*QyV7^<hGD", b"^}gvXcsN*/#%f[5X"),
    ("n5_req_0x1d590", "ÈÅÚ¼ñº%8p%B§åæģęeU-=2".encode("utf-8"), b"VRL?:^O#djN=&j9u"),
    ("n6_resp_0x1d5a0", b"S%W:y0*QyV7^<hfN", b"^}gvXcsN*/#%f[5X"),
    ("n6_req_0x1d5a8", "ÈÅÚ¼ñº%8p%B§åæģęeU%8v".encode("utf-8"), b"VRL?:^O#djN=&j9u"),
    ("n7_resp_0x1d5b0", b"Uc{Wcf8*QyV7^<hG", b"^vKvXcsN*/9%f[5X"),
    ("n7_req_0x1d5c0", "%8p%B§ÈÅÚ¼ñºåæģęeU-=3".encode("utf-8"), b"VRL?:^O#djN=&j9u"),
    ("n8_resp_0x1d5c8", "<©bñq¢=7áÓ¢\u00adÄÉrÄ/eºH+".encode("utf-8"), b"^vK0XcsN*/9_f[5X"),
    ("n8_req_0x1d5d8", "%ÅÚ¼ñºåæģęeU-=8p%B§È3".encode("utf-8"), b"KNy#8vaFMW&UERK*"),
    ("n9_resp_0x1d5e8", "n©bÄÉrñq¢=7áÓ¢\u00adÄ/eºR+".encode("utf-8"), b"GcYT3dRZOWc5ZWR3"),
    ("n9_req_0x1d5f8", "ºåæģęeU%ÅÚ¼ñ-#tp%B§È3".encode("utf-8"), b"EDnAW@dZmmFHTT(8"),
    ("m0_resp_0x1d608", "Érñq¢%y©bÄ7áÓ¢\u00adÄ/eºN-".encode("utf-8"), b"PKuM9ajQ0tlvSkin"),
    ("m0_req_0x1d618", "ºåæģęcR*ÅÚ¼ñ+(pP%B§È7".encode("utf-8"), b"QwEM#vVwmk1EC(8R"),
    ("m1_resp_0x1d628", "Éxñq¢%y©bÄ9áÓ¢\u00adÄ@uºC+".encode("utf-8"), b"LBeQ3bzo0fsvOgin"),
    ("m1_req_0x1d638", "[Ó-©zñ1e¢\u00adÄ¢áºÉqÄ50rK".encode("utf-8"), b"aGwMm2vVwmk1EC[m"),
    ("m2_resp_0x1d648", "<©b&ñ7áÓ¢\u00adÄÉdÄ%g¢5ºX+".encode("utf-8"), b"?eNO0CsQ-<1_=(RX"),
    ("m2_req_0x1d658", "ºåæģęeE+%ÅÚ¼ñ/xp%B§È3".encode("utf-8"), b"Ps7*Cn#pZ&0aB2_!"),
    ("m3_resp_0x1d668", b"B/+.:__v@[U?+HsN", b"+(K2z@pi%&#%f[5X"),
    ("m3_req_0x1d678", "B§åÈÅÚ¼ñº%np%æģęeF%b7".encode("utf-8"), b"HsAm:^cMdjN=&j9u"),
    ("m4_resp_0x1d688", "B[{Ä}©Ó?Éñyp¢\u00ad¢ábºg0Ä".encode("utf-8"), b"Eo=@zH:+,_{p9c.V"),
    ("m4_req_0x1d698", b")D8dT+%_1P<ouO=@", b"?8,N*3l/Do0TG!7>"),
    ("m5_resp_0x1d6a8", b"(/*+y04EYL9.:KGD", b"vXcR^}gK_/#%f[5X"),
    ("m5_req_0x1d6b8", "È%8p%B§åæģęeÅÚ¼ñºM*+2".encode("utf-8"), b"AZagl4%L?:^O#djN"),
    ("m6_resp_0x1d6c8", b"#%#G?<A9FD>5}20s", b"%pKRjk?(]-]pje*V"),
    ("m6_req_0x1d6d8", b"O=SmLTcPcwQRC<Sm", b"SM{3ePiWn76WB/Y*"),
    ("m7_resp_0x1d6e8", "©ñWp¢\u00ad[C5Ó+ÉbÄ¢ámÄ5oº".encode("utf-8"), b"Vv-kLRr^*03UPw#U"),
    ("m7_req_0x1d6f8", b"I&1/_%,-,&#Gz0^@", b")3l%_o0*!H.:7[]{"),
    ("m8_resp_0x1d708", b"@.a^?&@6FD>?}20s", b"78+Xxw?(]-]pje)V"),
    ("m8_req_0x1d718", b"#(KMqicPcwQRC<Sm", b"6WB/SM{3ePiWncY*"),
    ("m9_resp_0x1d720", b"PY(r0MC/2XC8Y5qM", b"^vKvXcsN*/9%f[5X"),
    ("m9_req_0x1d728", "Ó[Ä50_MñlW¢\u00adÄ¢áº©ÉoUi".encode("utf-8"), b"XsW,jN=&j9u:^5#d"),
    ("pkey_CE_0x1e540", "Ó}©-xñlp¢\u00adÄ¢áºÉrÄ*sI%".encode("utf-8"), b"nQgPpH+z/kL/bv6Y"),
    ("step2pkey_CE_0x1e548", "7áÓ[©bñq¢=¢\u00adÄÉrÄ/eºE%".encode("utf-8"), b"Yaw*841%@QulPw#U"),
    ("Stage1_0x1e5d8", b"D9k32Lx1gvlVWdfE", b"nQgPpH+z/kL/bv6Y"),
    ("Helper_0x1d3b0", b"T9kkKLx1gvlVWdfE", b"nQgPpH+z/kL/bv6Y"),
]

# ===================== PHONE =====================

def normalize_input_phone(value) -> str:
    if isinstance(value, bool) or value is None:
        raise ValueError('Invalid phone number')
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError('Phone number must be an integer')
        value = int(value)
    phone = str(value).strip().translate(str.maketrans(
        '\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9',
        '01234567890123456789'))
    phone = re.sub(r'[\s().\-\u200e\u200f\u061c]', '', phone)
    explicit_country = phone.startswith(('+', '00967'))
    country_removed = False
    for prefix in ('+967', '00967', '967'):
        if phone.startswith(prefix) and 7 <= len(phone[len(prefix):]) <= 10:
            phone = phone[len(prefix):]
            country_removed = True
            break
    if explicit_country and not country_removed:
        raise ValueError('Incomplete international number or unsupported country prefix')
    if not phone or not phone.isascii() or not phone.isdigit():
        raise ValueError('Use a Yemen number or the +967 country prefix')
    if explicit_country and len(phone.lstrip('0')) < 7:
        raise ValueError('Incomplete international phone number')
    if not 3 <= len(phone.lstrip('0')) <= 15:
        raise ValueError('Invalid phone number length')
    return phone

def canonical_phone(phone: str) -> str:
    phone = normalize_input_phone(phone)
    normalized = phone.lstrip('0') or '0'
    if len(normalized) < 3:
        raise ValueError("phone must contain at least three significant digits")
    return normalized

def select_route(phone: str, codeycompany: Optional[int] = None) -> Tuple[str, int, str]:
    phone = canonical_phone(phone)
    if codeycompany is None:
        codeycompany = int(phone[:2]) if len(phone) >= 9 and phone[:2] in COMPANY_PREFIXES else 0
    family = "n" if codeycompany == 77 else "m"
    server = family + phone[2]
    base = urlsplit(URL)
    url = base._replace(netloc=server + ".masirahtv.store").geturl()
    return server, codeycompany, url

# ===================== ENCRYPTION =====================

def format_request_timestamp(instant: datetime) -> str:
    # Confirmed from archive 3333: the app serializes MINUTE: HOUR, not HOUR:MINUTE.
    # Example: local 03:42 becomes "17-12-2026 42:3".
    return f"{instant.day}-{instant.month}-{instant.year} {instant.minute}:{instant.hour}"


def _timezone_for_offset(instant: datetime, utc_offset):
    if utc_offset is None:
        # "auto" means use the computer's configured local timezone for this instant,
        # including its daylight-saving rule.
        local = instant.astimezone()
        if local.utcoffset() is None:
            raise ValueError("Could not determine the local UTC offset")
        return local
    if not -24 < float(utc_offset) < 24:
        raise ValueError("UTC offset must be between -24 and 24")
    return instant.astimezone(timezone(timedelta(hours=float(utc_offset))))


def build_user(phone, server, codeycompany=77, utc_offset=2, *, timestamp=None, random_text=None):
    phone = canonical_phone(phone)
    if utc_offset is not None and not -24 < float(utc_offset) < 24:
        raise ValueError("UTC offset must be between -24 and 24")
    if server not in {f"{p}{i}" for p in ("n", "m") for i in range(10)}:
        raise ValueError("Unsupported server profile")
    materials = {name: (key, iv) for name, key, iv in SERVER_KEYS_TABLE}
    pkey = materials["pkey_CE_0x1e540"][0].decode("utf-8")
    key1 = (pkey[:-4] + "78rk").encode("utf-8")
    key2 = materials["step2pkey_CE_0x1e548"][0]
    outer = next((key, iv) for name, key, iv in SERVER_KEYS_TABLE
                 if name.startswith(server + "_resp_"))

    def encrypt(text, key, iv=None):
        cipher = AES.new(key, AES.MODE_ECB) if iv is None else AES.new(key, AES.MODE_CBC, iv)
        return base64.b64encode(cipher.encrypt(pad(text.encode("utf-8"), 16))).decode("ascii")

    if timestamp is None:
        now_utc = datetime.now(timezone.utc)
        timestamp = format_request_timestamp(_timezone_for_offset(now_utc, utc_offset))
    if random_text is None:
        random_text = "".join(chr(secrets.randbelow(33) + 89) for _ in range(16))
    if len(random_text) != 16 or any(not 89 <= ord(c) <= 121 for c in random_text):
        raise ValueError("Invalid random text")

    inner = json.dumps(
        {"Nrakamaltaphone": phone, "codeycompany": codeycompany, "version": 14},
        ensure_ascii=False, separators=(",", ":"))
    first = encrypt(inner, key1)
    date_key, date_iv = "T7(rmMC/2lCnhSQN|Y6YM2g*MC/2lCnh-".split("|")
    encrypted_time = encrypt(timestamp, date_key.encode(), date_iv.encode())
    combined = encrypted_time + "|" + random_text[:10] + first + random_text[10:]
    outer_key, outer_iv = outer
    return encrypt(encrypt(combined, key2), outer_key,
                   outer_iv if server in OUTER_CBC_SERVERS else None)

# ===================== CLOCK SYNC =====================

def synchronize_timestamp(utc_offset=2, url=URL):
    """Read the target server's HTTP Date header; never silently fall back to PC time.

    The archive's device timezone is UTC+2. Pass utc_offset=None / --utc-offset auto
    to use the current computer's configured timezone instead.
    """
    if utc_offset is not None and not -24 < float(utc_offset) < 24:
        raise ValueError("UTC offset must be between -24 and 24")

    parts = urlsplit(url)
    root_url = f"{parts.scheme}://{parts.netloc}/"
    probe_urls = [url]
    if root_url != url:
        probe_urls.append(root_url)

    last_error = None
    for probe_url in probe_urls:
        started = time.monotonic()
        response = None
        try:
            probe = urllib.request.Request(
                probe_url,
                headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
                method="HEAD",
            )
            try:
                response = urllib.request.urlopen(probe, timeout=10)
            except urllib.error.HTTPError as error:
                # Some API routes answer HEAD with 405 but still provide a valid Date header.
                response = error
                if error.code == 429 or error.code >= 500:
                    raise

            date_value = response.headers.get("Date")
            if not date_value:
                raise ValueError(f"No Date header returned by {probe_url}")
            server_date = parsedate_to_datetime(date_value)
            if server_date.tzinfo is None:
                server_date = server_date.replace(tzinfo=timezone.utc)

            age_text = response.headers.get("Age", "0")
            try:
                age = max(0.0, float(age_text))
            except (TypeError, ValueError):
                age = 0.0

            rtt = time.monotonic() - started
            # HTTP Date is UTC and has one-second resolution. Age + half RTT gives
            # a practical estimate of current server time for this single request.
            server_now = server_date.astimezone(timezone.utc) + timedelta(seconds=age + rtt / 2)
            local_now = _timezone_for_offset(server_now, utc_offset)
            stamp = format_request_timestamp(local_now)
            offset = local_now.utcoffset()
            offset_hours = offset.total_seconds() / 3600 if offset else 0.0
            print(f"[CLOCK] source={probe_url} Date={date_value} Age={age:g}s RTT={rtt:.3f}s")
            print(f"[CLOCK] offset={offset_hours:+g}h -> payload timestamp={stamp}")
            return stamp
        except urllib.error.HTTPError as error:
            if error.code == 429 or error.code >= 500:
                raise
            last_error = error
        except (OSError, ValueError, TypeError, OverflowError) as error:
            last_error = error
        finally:
            if response is not None:
                response.close()

    raise RuntimeError(
        "Could not obtain a trustworthy Date header from the target server; "
        "request was not sent. " + str(last_error)
    )

# ===================== REQUEST =====================

def prepare_request(phone, user_token, codeycompany=None):
    """Build the exact HTTP body and ordered headers observed in archive 3333."""
    request_phone = canonical_phone(phone)
    server, codeycompany, query_url = select_route(request_phone, codeycompany)
    payload = {
        "certification": None,
        "user": user_token,
        "Auth": AUTH_B + "      ",
        "phone": int(request_phone),
        "User_Agent": UA_ANDROID,
        "numZ": 6,
        "versionApp": 14,
        "cookie": COOKIE,
        "username": request_phone,
        "password": request_phone + "\u064e",
        "domain": "https://pro.alzaem.net/",
    }
    # Compact separators are essential: the archive's body is 750 bytes for a
    # 280-character user value. Default json.dumps spacing does not match it.
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    parts = urlsplit(query_url)
    headers = [
        ("user-agent", "Dart/3.10 (dart:io)"),
        ("version", "94"),
        ("accept-encoding", "gzip"),
        ("content-length", str(len(body))),
        ("operatingsystem", "android"),
        ("host", parts.netloc),
        ("auth", AUTH_H),
        ("content-type", "application/json; charset=UTF-8"),
        ("operatingsystemversion", "RP1A.200720.012.A307FNXXU2CUJ2"),
    ]
    return query_url, body, headers


def send_http11_post(url, body, headers, timeout=50):
    """Send HTTP/1.1 without urllib's extra Connection/identity headers."""
    parts = urlsplit(url)
    if parts.scheme.lower() != "https" or not parts.hostname:
        raise ValueError("Only HTTPS endpoints are supported")
    target = parts.path or "/"
    if parts.query:
        target += "?" + parts.query

    conn = http.client.HTTPSConnection(
        parts.hostname,
        parts.port or 443,
        timeout=timeout,
        context=ssl.create_default_context(),
    )
    try:
        conn.putrequest("POST", target, skip_host=True, skip_accept_encoding=True)
        for name, value in headers:
            conn.putheader(name, value)
        conn.endheaders(body)
        response = conn.getresponse()
        raw_body = response.read()  # http.client also removes chunked transfer framing.
        response_headers = {}
        for name, value in response.getheaders():
            response_headers.setdefault(name.lower(), []).append(value)
        return response.status, response.reason, raw_body, response_headers
    finally:
        conn.close()


def decode_http_content(raw_body, response_headers):
    enc_values = response_headers.get("content-encoding", [])
    enc = ",".join(enc_values).lower().strip()
    if not enc or enc == "identity":
        return raw_body
    encodings = [x.strip() for x in enc.split(",") if x.strip()]
    for item in reversed(encodings):
        if item == "gzip":
            raw_body = gzip.decompress(raw_body)
        elif item == "deflate":
            try:
                raw_body = zlib.decompress(raw_body)
            except zlib.error:
                raw_body = zlib.decompress(raw_body, -zlib.MAX_WBITS)
        elif item == "identity":
            continue
        else:
            raise ValueError(f"Unsupported Content-Encoding: {item}")
    return raw_body

# ===================== DECRYPTION =====================

def try_single_decrypt(ct_bytes, key_b, iv_b, use_cbc):
    if len(key_b) not in (16, 24, 32):
        return None
    if len(ct_bytes) == 0 or len(ct_bytes) % 16 != 0:
        return None
    try:
        if use_cbc:
            if len(iv_b) < 16:
                return None
            cipher = AES.new(key_b, AES.MODE_CBC, iv_b[:16])
        else:
            cipher = AES.new(key_b, AES.MODE_ECB)
        return unpad(cipher.decrypt(ct_bytes), 16)
    except Exception:
        return None

def decode_b64_strict(text):
    cleaned = "".join(text.split())
    if not cleaned:
        return None
    try:
        return base64.b64decode(cleaned, validate=True)
    except Exception:
        return None

def try_parse_and_save_json(text, output_file, info):
    stripped = text.strip()
    if not stripped.startswith(("{", "[")):
        return False
    try:
        json.loads(stripped)
    except json.JSONDecodeError:
        return False
    with open(output_file, "w", encoding="utf-8") as out_f:
        out_f.write(stripped)
    print(f"[+] {info} -> {output_file}")
    return True

def test_two_layer_pipeline(raw_b64_text, label, output_file="decoded.json"):
    if try_parse_and_save_json(raw_b64_text, output_file, f"[{label}] direct JSON"):
        return True
    outer_bytes = decode_b64_strict(raw_b64_text)
    if outer_bytes is None:
        print(f"[!] [{label}] not valid base64 or JSON")
        return False
    print(f"[*] [{label}] testing {len(outer_bytes)} bytes")
    if len(outer_bytes) % 16 != 0:
        print(f"  [!] length {len(outer_bytes)} not multiple of 16")

    for k_label, k_bytes, iv_bytes in SERVER_KEYS_TABLE:
        if len(k_bytes) not in (16, 24, 32):
            continue
        for outer_cbc in (False, True):
            mode_name = "CBC" if outer_cbc else "ECB"
            step1_pt = try_single_decrypt(outer_bytes, k_bytes, iv_bytes, outer_cbc)
            if not step1_pt:
                continue
            try:
                step1_str = step1_pt.decode("utf-8")
            except UnicodeDecodeError:
                step1_str = ""
            if step1_str and try_parse_and_save_json(step1_str, output_file, f"{k_label} ({mode_name}) layer1"):
                return True
            inner_ct = decode_b64_strict(step1_str) if step1_str else None
            if inner_ct and len(inner_ct) > 0 and len(inner_ct) % 16 == 0:
                for inner_cbc in (True, False):
                    inner_mode = "CBC" if inner_cbc else "ECB"
                    step2_pt = try_single_decrypt(inner_ct, FINAL_CBC_KEY_0x4642e4, FINAL_CBC_IV_0x464140, inner_cbc)
                    if not step2_pt:
                        continue
                    try:
                        final_text = step2_pt.decode("utf-8")
                    except UnicodeDecodeError:
                        continue
                    if try_parse_and_save_json(final_text, output_file, f"{k_label} ({mode_name}) -> FINAL ({inner_mode})"):
                        return True

    for outer_cbc in (True, False):
        outer_mode = "CBC" if outer_cbc else "ECB"
        step1_rev = try_single_decrypt(outer_bytes, FINAL_CBC_KEY_0x4642e4, FINAL_CBC_IV_0x464140, outer_cbc)
        if not step1_rev:
            continue
        try:
            rev_str = step1_rev.decode("utf-8")
        except UnicodeDecodeError:
            rev_str = ""
        if rev_str and try_parse_and_save_json(rev_str, output_file, f"REVERSE: FINAL ({outer_mode})"):
            return True
        rev_inner_ct = decode_b64_strict(rev_str) if rev_str else None
        target_bytes = rev_inner_ct if rev_inner_ct else step1_rev
        for k_label, k_bytes, iv_bytes in SERVER_KEYS_TABLE:
            if len(k_bytes) not in (16, 24, 32):
                continue
            for inner_cbc in (False, True):
                inner_mode = "CBC" if inner_cbc else "ECB"
                step2_rev = try_single_decrypt(target_bytes, k_bytes, iv_bytes, inner_cbc)
                if not step2_rev:
                    continue
                try:
                    rev_final_text = step2_rev.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                if try_parse_and_save_json(rev_final_text, output_file, f"REVERSE: FINAL ({outer_mode}) -> {k_label} ({inner_mode})"):
                    return True

    print("  [i] key scan failed; may require substring before base64")
    return False

# ===================== QUERY =====================

def run_query(phone, utc_offset=2, out_file="response.txt"):
    request_phone = canonical_phone(phone)
    server, codeycompany, query_url = select_route(request_phone)
    print(f"[ROUTE] server={server} | company={codeycompany} | phone={request_phone}")
    try:
        # One fresh Date probe per query. No local-clock fallback is allowed.
        timestamp = synchronize_timestamp(utc_offset, query_url)
        print(f"[TIME] encrypted timestamp={timestamp}")
    except Exception as e:
        print(f"[STOP] server time synchronization failed: {type(e).__name__}: {e}")
        return None

    user_token = build_user(request_phone, server, codeycompany, utc_offset, timestamp=timestamp)
    url, body_bytes, headers = prepare_request(request_phone, user_token, codeycompany)
    print(f"[REQUEST] method=POST | body={len(body_bytes)} bytes | user={len(user_token)} chars")

    try:
        status, reason, raw_body, response_headers = send_http11_post(
            url, body_bytes, headers, timeout=50
        )
        body_bytes = decode_http_content(raw_body, response_headers)
        body = body_bytes.decode("utf-8", errors="replace")
        with open(out_file, "w", encoding="utf-8", newline="") as out_f:
            out_f.write(body)

        if status != 200:
            print(f"[HTTP {status}] {reason} | response saved={out_file}")
            print(f"  body: {body[:500]}")
            return None

        print(f"[SUCCESS] HTTP={status} | len={len(body)} | saved={out_file}")
        return body
    except Exception as e:
        print(f"[ERROR] {type(e).__name__}: {e}")
        return None

# ===================== MAIN =====================


from collections import deque
import io
import json
import logging
import os
import random
import sqlite3
import tempfile
import threading
import time

try:
    from rich import box
    from rich.console import Console, Group
    from rich.live import Live
    from rich.panel import Panel
    from rich.progress import BarColumn, Progress, TextColumn
    from rich.table import Table
    from rich.text import Text
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

KNOWN_RECORD_KEYS = {
    "id_id", "fullname", "phoneNumber", "DatecreateAt_",
    "isbad", "providers", "CreatedAt", "providersUser",
}


# =========================================================
# 1. إعداد وسائط سطر الأوامر والتحقق منها
# =========================================================

def build_arg_parser():
    parser = argparse.ArgumentParser(
        description="NumberQuery M14 - query single or multiple phone numbers"
    )
    parser.add_argument("--init-db", action="store_true",
                        help="Initialize the SQLite database schema and exit")
    parser.add_argument("--phone", type=str, default=None,
                        help="Single phone number (e.g. 775879632 or +967775879632)")
    parser.add_argument("--file", "-f", type=str, default=None,
                        help="Text file containing phone numbers (one per line)")
    parser.add_argument("--db", type=str, default="results.db",
                        help="SQLite database path (default: results.db)")
    parser.add_argument("--failed-file", type=str, default="failed.txt",
                        help="File to store failed phone numbers for retry (default: failed.txt)")
    parser.add_argument("--log-file", type=str, default="query.log",
                        help="Log file for all queries (default: query.log)")
    parser.add_argument("--failed-log-file", type=str, default="failed.log",
                        help="Log file for failed queries with detailed reasons (default: failed.log)")
    parser.add_argument("--retry-failed", action="store_true",
                        help="Retry phone numbers saved in --failed-file")
    parser.add_argument("--shuffle", action="store_true",
                        help="Shuffle phone numbers order before querying")
    parser.add_argument("--workers", "-w", type=int, default=1,
                        help="Number of concurrent workers (default: 1)")
    parser.add_argument("--delay", type=str, default="0",
                        help="Delay in seconds per worker: fixed (e.g. 1.5) or range (e.g. 1-3)")
    parser.add_argument("--no-dashboard", action="store_true",
                        help="Disable Rich terminal dashboard and use plain text output")
    parser.add_argument("--save-raw-json", action="store_true",
                        help="Store full raw JSON per record in DB (increases DB size)")
    parser.add_argument("--utc-offset", default="2",
                        help="Client timezone offset. Default 2; use 'auto' or a number (-24 to 24)")
    parser.add_argument("--out", type=str, default="response.txt",
                        help="Raw response file for single-worker mode (default: response.txt)")
    parser.add_argument("--decoded-out", type=str, default="decoded.json",
                        help="Decoded JSON output for single-worker mode (default: decoded.json)")
    return parser


def parse_utc_offset(value, parser):
    if value.strip().lower() == "auto":
        return None
    try:
        offset = float(value)
    except ValueError:
        parser.error("--utc-offset must be 'auto' or a number between -24 and 24")
    if not -24 < offset < 24:
        parser.error("--utc-offset must be between -24 and 24")
    return offset


def parse_delay(value, parser):
    val = value.strip()
    if "-" in val:
        parts = val.split("-", 1)
        try:
            low, high = float(parts[0]), float(parts[1])
        except ValueError:
            parser.error("--delay must be a number (e.g. 1.5) or range (e.g. 1-3)")
        if low < 0 or high < 0 or low > high:
            parser.error("--delay range must be non-negative with min <= max (e.g. 1-3)")
        return (low, high)
    try:
        sec = float(val)
    except ValueError:
        parser.error("--delay must be a number (e.g. 1.5) or range (e.g. 1-3)")
    if sec < 0:
        parser.error("--delay must be >= 0")
    return (sec, sec)


def parse_workers(value, parser):
    if value < 1:
        parser.error("--workers must be >= 1")
    return value


def sleep_delay(delay_range, stop_event=None):
    low, high = delay_range
    if high <= 0:
        return
    wait_time = low if low == high else random.uniform(low, high)
    if wait_time > 0:
        if stop_event is not None:
            stop_event.wait(wait_time)
        else:
            time.sleep(wait_time)


def format_duration(seconds):
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


# =========================================================
# 2. لوحة التحكم الحية في الترمينال (Rich Dashboard)
# =========================================================

class QueryDashboard:
    """لوحة تحكم حية تعرض التقدم وحالة العمال وآخر العمليات دون تداخل."""

    def __init__(self, mode, total, num_workers, db_path, delay_str, shuffle, orig_stdout, max_events=8):
        self.mode = mode
        self.total = total
        self.num_workers = num_workers
        self.db_path = os.path.basename(db_path)
        self.delay_str = delay_str
        self.shuffle = shuffle
        self.start_time = time.time()
        self._lock = threading.Lock()

        self.succeeded = 0
        self.failed = 0
        self.skipped = 0
        self.total_records = 0
        self.status_banner = "RUNNING"

        self.workers = {
            wid: {"phone": "-", "state": "Starting", "done": 0}
            for wid in range(1, num_workers + 1)
        }
        self.recent_events = deque(maxlen=max_events)
        self.console = Console(file=orig_stdout)

    def set_banner(self, text):
        with self._lock:
            self.status_banner = text

    def set_worker_state(self, worker_id, state, phone=None):
        with self._lock:
            w = self.workers.get(worker_id)
            if w is not None:
                w["state"] = state
                if phone is not None:
                    w["phone"] = phone

    def record_success(self, worker_id, idx, phone, records_count):
        now = time.strftime("%H:%M:%S")
        with self._lock:
            self.succeeded += 1
            self.total_records += records_count
            if worker_id in self.workers:
                self.workers[worker_id]["done"] += 1
                self.workers[worker_id]["state"] = "Done"
            self.recent_events.append(
                (now, "green", f"W{worker_id:<2} [{idx}/{self.total}] DONE  {phone} ({records_count} records)")
            )

    def record_skip(self, worker_id, idx, phone):
        now = time.strftime("%H:%M:%S")
        with self._lock:
            self.skipped += 1
            if worker_id in self.workers:
                self.workers[worker_id]["done"] += 1
                self.workers[worker_id]["state"] = "Skipped"
            self.recent_events.append(
                (now, "yellow", f"W{worker_id:<2} [{idx}/{self.total}] SKIP  {phone} (already in DB)")
            )

    def record_failure(self, worker_id, idx, phone, reason, status="FAIL"):
        now = time.strftime("%H:%M:%S")
        short_reason = reason if len(reason) <= 90 else reason[:87] + "..."
        with self._lock:
            self.failed += 1
            if worker_id in self.workers:
                self.workers[worker_id]["done"] += 1
                self.workers[worker_id]["state"] = status
            self.recent_events.append(
                (now, "red", f"W{worker_id:<2} [{idx}/{self.total}] {status:<5} {phone} -> {short_reason}")
            )

    def __rich__(self):
        with self._lock:
            succeeded = self.succeeded
            failed = self.failed
            skipped = self.skipped
            total_records = self.total_records
            banner = self.status_banner
            workers_snap = {k: dict(v) for k, v in self.workers.items()}
            events_snap = list(self.recent_events)

        processed = succeeded + failed + skipped
        elapsed = max(0.001, time.time() - self.start_time)
        rate_per_min = (processed / elapsed) * 60.0
        remaining = max(0, self.total - processed)
        eta_str = format_duration(remaining / (processed / elapsed)) if processed > 0 else "--:--:--"

        # 1. شريط التقدم والإحصائيات
        progress = Progress(
            TextColumn("[bold cyan]{task.percentage:>5.1f}%"),
            BarColumn(bar_width=None, complete_style="green", finished_style="bold green"),
            TextColumn("[bold]{task.completed}/{task.total}"),
            expand=True,
        )
        progress.add_task("query", total=max(1, self.total), completed=processed)

        stats_grid = Table.grid(expand=True)
        stats_grid.add_column(justify="left")
        stats_grid.add_column(justify="center")
        stats_grid.add_column(justify="center")
        stats_grid.add_column(justify="right")
        stats_grid.add_row(
            f"[bold green]Succeeded:[/bold green] {succeeded}   "
            f"[bold red]Failed:[/bold red] {failed}"
            + (f"   [bold yellow]Skipped:[/bold yellow] {skipped}" if skipped else ""),
            f"[bold cyan]Records:[/bold cyan] {total_records:,}",
            f"[bold magenta]Speed:[/bold magenta] {rate_per_min:.1f}/min",
            f"[bold]Elapsed:[/bold] {format_duration(elapsed)}  [bold]ETA:[/bold] {eta_str}",
        )

        banner_color = "green" if banner == "RUNNING" else ("yellow" if "STOP" in banner else "cyan")
        header_panel = Panel(
            Group(progress, stats_grid),
            title=(
                f"[bold cyan]NumberQuery Dashboard[/bold cyan] | "
                f"[bold]{self.mode}[/bold] | DB: {self.db_path} | "
                f"Workers: {self.num_workers} | Delay: {self.delay_str}s | "
                f"Shuffle: {self.shuffle}"
            ),
            subtitle=f"[{banner_color}]{banner}[/{banner_color}] (Press Ctrl+C to stop safely)",
            border_style="cyan",
        )

        # 2. جدول العمال
        workers_table = Table(
            box=box.SIMPLE_HEAD,
            expand=True,
            padding=(0, 1),
            header_style="bold cyan",
        )
        workers_table.add_column("Worker", width=8)
        workers_table.add_column("Current Phone", width=18)
        workers_table.add_column("Status", width=16)
        workers_table.add_column("Done", justify="right", width=8)

        state_styles = {
            "Querying": "bold yellow",
            "Sleeping": "dim cyan",
            "Done": "green",
            "Finished": "bold green",
            "FAIL": "red",
            "ERROR": "bold red",
            "INVALID": "red",
            "Skipped": "yellow",
        }
        for wid, info in workers_snap.items():
            st = info["state"]
            style = state_styles.get(st, "white")
            workers_table.add_row(
                f"W{wid}",
                str(info["phone"]),
                f"[{style}]{st}[/{style}]",
                str(info["done"]),
            )

        workers_panel = Panel(workers_table, title="[bold]Active Workers[/bold]", border_style="blue")

        # 3. سجل آخر العمليات
        events_text = Text()
        if not events_snap:
            events_text.append("Waiting for first result...", style="dim")
        else:
            for i, (ts, color, msg) in enumerate(events_snap):
                if i > 0:
                    events_text.append("\n")
                events_text.append(f"{ts} ", style="dim")
                events_text.append(msg, style=color)

        events_panel = Panel(events_text, title="[bold]Recent Activity[/bold]", border_style="magenta")

        return Group(header_panel, workers_panel, events_panel)


# =========================================================
# 3. إعداد نظام الـ Logging والتقاط تفاصيل الأخطاء لكل عامل
# =========================================================

class ThreadLocalOutputTee:
    """يلتقط مخرجات stdout/stderr لكل عامل على حدة دون تداخل، مع إمكانية كتمها في وضع Dashboard."""

    def __init__(self, stream, suppress_passthrough=False):
        self._stream = stream
        self._suppress_passthrough = suppress_passthrough
        self._local = threading.local()
        self._lock = threading.Lock()

    def set_suppress(self, value):
        self._suppress_passthrough = value

    def start_capture(self):
        self._local.buf = io.StringIO()

    def stop_capture(self):
        buf = getattr(self._local, "buf", None)
        self._local.buf = None
        return buf.getvalue() if buf is not None else ""

    def write(self, data):
        buf = getattr(self._local, "buf", None)
        if buf is not None:
            buf.write(data)
        if self._suppress_passthrough:
            return len(data)
        with self._lock:
            return self._stream.write(data)

    def flush(self):
        if self._suppress_passthrough:
            return
        with self._lock:
            return self._stream.flush()

    def __getattr__(self, name):
        return getattr(self._stream, name)


def extract_detailed_reason(captured_text, default_reason):
    lines = [line.strip() for line in captured_text.splitlines() if line.strip()]
    for prefix in ("[STOP]", "[ERROR]", "[FAIL]"):
        matched = []
        for idx, line in enumerate(lines):
            if line.startswith(prefix):
                entry = line
                if idx + 1 < len(lines) and not lines[idx + 1].startswith("["):
                    entry = f"{entry} {lines[idx + 1]}"
                matched.append(entry)
        if matched:
            return " | ".join(matched)
    if lines:
        return f"{default_reason} | last_output={lines[-1]}"
    return default_reason


def ensure_parent_dir(file_path):
    parent = os.path.dirname(os.path.abspath(file_path))
    if parent and not os.path.exists(parent):
        os.makedirs(parent, exist_ok=True)


def setup_loggers(log_file, failed_log_file):
    ensure_parent_dir(log_file)
    ensure_parent_dir(failed_log_file)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    all_logger = logging.getLogger("number_query.all")
    all_logger.setLevel(logging.INFO)
    all_logger.propagate = False
    all_logger.handlers.clear()
    all_handler = logging.FileHandler(log_file, mode="a", encoding="utf-8")
    all_handler.setFormatter(formatter)
    all_logger.addHandler(all_handler)

    failed_logger = logging.getLogger("number_query.failed")
    failed_logger.setLevel(logging.ERROR)
    failed_logger.propagate = False
    failed_logger.handlers.clear()
    failed_handler = logging.FileHandler(failed_log_file, mode="a", encoding="utf-8")
    failed_handler.setFormatter(formatter)
    failed_logger.addHandler(failed_handler)

    return all_logger, failed_logger


def close_loggers(all_logger, failed_logger):
    for logger in (all_logger, failed_logger):
        for handler in list(logger.handlers):
            handler.close()
            logger.removeHandler(handler)


def log_success(all_logger, phone, records_count, worker_id=None):
    prefix = f"W{worker_id} | " if worker_id is not None else ""
    all_logger.info("%sSUCCESS | phone=%s | records=%d", prefix, phone, records_count)


def log_failure(all_logger, failed_logger, phone, reason, status="FAIL", worker_id=None):
    prefix = f"W{worker_id} | " if worker_id is not None else ""
    msg = f"{prefix}{status} | phone={phone} | reason={reason}"
    all_logger.error(msg)
    failed_logger.error(msg)


# =========================================================
# 4. دوال قاعدة البيانات (SQLite - Many-to-One)
# =========================================================

def init_db(db_path):
    ensure_parent_dir(db_path)

    conn = sqlite3.connect(db_path, timeout=30.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA cache_size=-64000;")
    conn.execute("PRAGMA temp_store=MEMORY;")
    conn.execute("PRAGMA foreign_keys=ON;")

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS phones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT NOT NULL UNIQUE,
            records_count INTEGER NOT NULL DEFAULT 0,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone_id INTEGER NOT NULL,
            id_id INTEGER,
            fullname TEXT,
            phoneNumber TEXT,
            DatecreateAt_ TEXT,
            isbad TEXT,
            providers TEXT,
            CreatedAt TEXT,
            provider_name TEXT,
            provider_photo TEXT,
            raw_json TEXT,
            FOREIGN KEY (phone_id) REFERENCES phones(id) ON DELETE CASCADE,
            UNIQUE(phone_id, id_id)
        );
    """)

    cols = {row[1] for row in conn.execute("PRAGMA table_info(records)")}
    if "phone_id" not in cols:
        conn.close()
        raise RuntimeError(
            f"Database '{db_path}' uses the old schema (records.phone). "
            f"Please specify a new --db path or migrate/delete the old file first."
        )

    conn.executescript("""
        CREATE INDEX IF NOT EXISTS idx_records_phone_id ON records(phone_id);
        CREATE INDEX IF NOT EXISTS idx_records_id_id ON records(id_id);

        CREATE VIEW IF NOT EXISTS records_view AS
        SELECT
            r.id,
            p.phone,
            r.id_id,
            r.fullname,
            r.phoneNumber,
            r.DatecreateAt_,
            r.isbad,
            r.providers,
            r.CreatedAt,
            r.provider_name,
            r.provider_photo,
            r.raw_json
        FROM records r
        JOIN phones p ON p.id = r.phone_id;
    """)
    conn.commit()
    return conn


def load_done_phones(conn):
    cur = conn.execute("SELECT phone FROM phones")
    return {row[0] for row in cur}


def save_success(conn, phone, items, save_raw_json=False):
    valid_items = [item for item in items if isinstance(item, dict)]

    with conn:
        conn.execute(
            """
            INSERT INTO phones (phone, records_count)
            VALUES (?, ?)
            ON CONFLICT(phone) DO UPDATE SET
                records_count = excluded.records_count,
                processed_at = CURRENT_TIMESTAMP
            """,
            (phone, len(valid_items)),
        )
        phone_id = conn.execute(
            "SELECT id FROM phones WHERE phone = ?", (phone,)
        ).fetchone()[0]

        rows = []
        for item in valid_items:
            p_user = item.get("providersUser")
            if not isinstance(p_user, dict):
                p_user = {}

            if save_raw_json:
                raw_payload = json.dumps(item, ensure_ascii=False)
            else:
                extra = {k: v for k, v in item.items() if k not in KNOWN_RECORD_KEYS}
                raw_payload = json.dumps(extra, ensure_ascii=False) if extra else None

            rows.append((
                phone_id,
                item.get("id_id"),
                item.get("fullname"),
                item.get("phoneNumber"),
                item.get("DatecreateAt_"),
                None if item.get("isbad") is None else str(item.get("isbad")),
                item.get("providers"),
                item.get("CreatedAt"),
                p_user.get("Name"),
                p_user.get("Photo"),
                raw_payload,
            ))

        if rows:
            conn.executemany("""
                INSERT OR IGNORE INTO records (
                    phone_id, id_id, fullname, phoneNumber, DatecreateAt_,
                    isbad, providers, CreatedAt, provider_name, provider_photo, raw_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, rows)


# =========================================================
# 5. دوال الملفات ومعالجة الاستعلام الواحد وتشغيل العمال
# =========================================================

def read_unique_lines(file_path):
    if not os.path.exists(file_path):
        return []
    lines = []
    seen = set()
    with open(file_path, "r", encoding="utf-8-sig") as f:
        for line in f:
            val = line.strip()
            if val and val not in seen:
                seen.add(val)
                lines.append(val)
    return lines


def write_failed_atomic(file_path, entries):
    ensure_parent_dir(file_path)
    tmp_path = f"{file_path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(f"{entry}\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, file_path)


def extract_items(decoded_val, decoded_path):
    data = decoded_val
    if isinstance(data, bool):
        if not data or not os.path.exists(decoded_path):
            return None
        with open(decoded_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    elif isinstance(data, str):
        data = json.loads(data)

    if isinstance(data, dict):
        return [data]
    if isinstance(data, list):
        return data
    return None


def process_one(phone_text, utc_offset, raw_out, decoded_out):
    stdout_tee = sys.stdout if isinstance(sys.stdout, ThreadLocalOutputTee) else None
    stderr_tee = sys.stderr if isinstance(sys.stderr, ThreadLocalOutputTee) else None

    def capture_call(fn, *fn_args):
        if stdout_tee:
            stdout_tee.start_capture()
        if stderr_tee:
            stderr_tee.start_capture()
        try:
            result = fn(*fn_args)
        finally:
            out_text = stdout_tee.stop_capture() if stdout_tee else ""
            err_text = stderr_tee.stop_capture() if stderr_tee else ""
        return result, f"{out_text}\n{err_text}".strip()

    response, query_output = capture_call(run_query, phone_text, utc_offset, raw_out)
    if response is None:
        reason = extract_detailed_reason(query_output, "No response received")
        return False, None, reason

    decoded, decode_output = capture_call(test_two_layer_pipeline, response, "query", decoded_out)
    if not decoded:
        reason = extract_detailed_reason(decode_output, "Could not decode response")
        return False, None, reason

    items = extract_items(decoded, decoded_out)
    if items is None:
        return False, None, f"Unexpected decoded JSON format (type={type(decoded).__name__})"

    return True, items, "OK"


def get_worker_io_paths(worker_id, num_workers, tmp_dir, default_raw_out, default_decoded_out):
    if num_workers == 1 or tmp_dir is None:
        return default_raw_out, default_decoded_out
    raw_out = os.path.join(tmp_dir, f"w{worker_id}_response.txt")
    decoded_out = os.path.join(tmp_dir, f"w{worker_id}_decoded.json")
    return raw_out, decoded_out


def run_worker_pool(num_workers, worker_fn, stop_event, all_logger, mode_name, dashboard=None):
    threads = [
        threading.Thread(target=worker_fn, args=(wid,), name=f"Worker-{wid}", daemon=True)
        for wid in range(1, num_workers + 1)
    ]

    def run_threads():
        for t in threads:
            t.start()
        try:
            while any(t.is_alive() for t in threads):
                for t in threads:
                    t.join(timeout=0.2)
            if dashboard is not None:
                dashboard.set_banner("COMPLETED")
        except KeyboardInterrupt:
            if dashboard is not None:
                dashboard.set_banner("STOPPING... waiting for active workers")
            else:
                print("\n[STOP] Interrupted by user. Waiting for active workers to finish safely...")
            all_logger.warning("STOP %s | Interrupted by user", mode_name)
            stop_event.set()
            for t in threads:
                t.join()
            if dashboard is not None:
                dashboard.set_banner("STOPPED SAFELY")

    if dashboard is not None:
        stdout_tee = sys.stdout if isinstance(sys.stdout, ThreadLocalOutputTee) else None
        stderr_tee = sys.stderr if isinstance(sys.stderr, ThreadLocalOutputTee) else None
        if stdout_tee:
            stdout_tee.set_suppress(True)
        if stderr_tee:
            stderr_tee.set_suppress(True)
        try:
            with Live(dashboard, console=dashboard.console, refresh_per_second=4, transient=False):
                run_threads()
        finally:
            if stdout_tee:
                stdout_tee.set_suppress(False)
            if stderr_tee:
                stderr_tee.set_suppress(False)
    else:
        run_threads()


# =========================================================
# 6. أوضاع التشغيل (Retry / Batch File / Single Phone)
# =========================================================

def run_retry_failed_mode(args, conn, done_phones, utc_offset, delay_range, all_logger, failed_logger, orig_stdout):
    if not os.path.exists(args.failed_file):
        print(f"[INFO] Failed file not found: {args.failed_file}")
        return

    original_pending = read_unique_lines(args.failed_file)
    if not original_pending:
        print(f"[INFO] No failed numbers to retry in {args.failed_file}")
        return

    work_list = list(original_pending)
    if args.shuffle:
        random.shuffle(work_list)

    total = len(work_list)
    num_workers = min(args.workers, total)
    work_iter = iter(enumerate(work_list, start=1))
    iter_lock = threading.Lock()
    state_lock = threading.Lock()
    stop_event = threading.Event()

    resolved_entries = set()
    counters = {"succeeded": 0, "still_failed": 0}

    use_dashboard = RICH_AVAILABLE and not args.no_dashboard
    dashboard = (
        QueryDashboard("RETRY", total, num_workers, args.db, args.delay, args.shuffle, orig_stdout)
        if use_dashboard else None
    )

    if not use_dashboard:
        print(
            f"[START] Retrying {total} failed numbers from {args.failed_file} | "
            f"Workers: {num_workers} | Shuffle: {args.shuffle} | Delay: {args.delay}s"
        )
    all_logger.info(
        "START RETRY | total=%d | workers=%d | shuffle=%s | delay=%s",
        total, num_workers, args.shuffle, args.delay,
    )

    tmp_ctx = tempfile.TemporaryDirectory(prefix="nq_retry_") if num_workers > 1 else None
    tmp_dir = tmp_ctx.name if tmp_ctx else None

    def worker(worker_id):
        raw_out, decoded_out = get_worker_io_paths(
            worker_id, num_workers, tmp_dir, args.out, args.decoded_out
        )
        tag = f"[W{worker_id}] " if num_workers > 1 else ""

        while not stop_event.is_set():
            with iter_lock:
                item = next(work_iter, None)
            if item is None:
                break

            idx, raw_entry = item
            if dashboard:
                dashboard.set_worker_state(worker_id, "Querying", raw_entry)

            try:
                phone_text = normalize_input_phone(raw_entry)
            except ValueError as e:
                reason = f"Invalid phone: {e}"
                with state_lock:
                    counters["still_failed"] += 1
                    if dashboard:
                        dashboard.record_failure(worker_id, idx, raw_entry, reason, status="INVALID")
                    else:
                        print(f"{tag}[{idx}/{total}] [FAIL] {raw_entry} -> {reason}")
                    log_failure(all_logger, failed_logger, raw_entry, reason, status="INVALID", worker_id=worker_id)
                continue

            with state_lock:
                if phone_text in done_phones:
                    resolved_entries.add(raw_entry)
                    if dashboard:
                        dashboard.record_skip(worker_id, idx, phone_text)
                    else:
                        print(f"{tag}[{idx}/{total}] [SKIP] {phone_text} already in DB")
                    continue

            try:
                ok, items, reason = process_one(phone_text, utc_offset, raw_out, decoded_out)
                with state_lock:
                    if ok:
                        save_success(conn, phone_text, items, args.save_raw_json)
                        done_phones.add(phone_text)
                        resolved_entries.add(raw_entry)
                        counters["succeeded"] += 1
                        if dashboard:
                            dashboard.record_success(worker_id, idx, phone_text, len(items))
                        else:
                            print(f"{tag}[{idx}/{total}] [DONE] {phone_text} ({len(items)} records)")
                        log_success(all_logger, phone_text, len(items), worker_id=worker_id)
                        if counters["succeeded"] % 100 == 0:
                            remaining = [e for e in original_pending if e not in resolved_entries]
                            write_failed_atomic(args.failed_file, remaining)
                    else:
                        counters["still_failed"] += 1
                        if dashboard:
                            dashboard.record_failure(worker_id, idx, phone_text, reason, status="FAIL")
                        else:
                            print(f"{tag}[{idx}/{total}] [FAIL] {phone_text} -> {reason}")
                        log_failure(all_logger, failed_logger, phone_text, reason, status="FAIL", worker_id=worker_id)
            except Exception as e:
                reason = f"{type(e).__name__}: {e}"
                with state_lock:
                    counters["still_failed"] += 1
                    if dashboard:
                        dashboard.record_failure(worker_id, idx, phone_text, reason, status="ERROR")
                    else:
                        print(f"{tag}[{idx}/{total}] [ERROR] {phone_text} -> {reason}")
                    log_failure(all_logger, failed_logger, phone_text, reason, status="ERROR", worker_id=worker_id)

            if not stop_event.is_set() and delay_range[1] > 0:
                if dashboard:
                    dashboard.set_worker_state(worker_id, "Sleeping")
                sleep_delay(delay_range, stop_event)

        if dashboard:
            dashboard.set_worker_state(worker_id, "Finished", "-")

    try:
        run_worker_pool(num_workers, worker, stop_event, all_logger, "RETRY", dashboard=dashboard)
    finally:
        remaining_failed = [e for e in original_pending if e not in resolved_entries]
        write_failed_atomic(args.failed_file, remaining_failed)
        if tmp_ctx is not None:
            tmp_ctx.cleanup()

    summary = (
        f"Retried: {counters['succeeded'] + counters['still_failed']} | "
        f"Succeeded: {counters['succeeded']} | Remaining failed: {len(remaining_failed)}"
    )
    print(f"[SUMMARY] {summary}")
    all_logger.info("SUMMARY RETRY | %s", summary)


def run_batch_file_mode(args, parser, conn, done_phones, utc_offset, delay_range, all_logger, failed_logger, orig_stdout):
    if not os.path.exists(args.file):
        parser.error(f"Input file not found: {args.file}")

    failed_lookup = set()
    for entry in read_unique_lines(args.failed_file):
        failed_lookup.add(entry)
        try:
            failed_lookup.add(normalize_input_phone(entry))
        except ValueError:
            pass

    to_process = []
    seen_normalized = set()
    skipped_done = 0
    skipped_failed = 0
    skipped_dup = 0
    invalid_new = 0

    ensure_parent_dir(args.failed_file)
    failed_fh = open(args.failed_file, "a", encoding="utf-8")

    def record_failed(entry):
        if entry not in failed_lookup:
            failed_fh.write(f"{entry}\n")
            failed_fh.flush()
            failed_lookup.add(entry)

    tmp_ctx = None
    try:
        with open(args.file, "r", encoding="utf-8-sig") as f:
            for line in f:
                raw_line = line.strip()
                if not raw_line:
                    continue
                try:
                    phone_text = normalize_input_phone(raw_line)
                except ValueError as e:
                    if raw_line in failed_lookup:
                        skipped_failed += 1
                    else:
                        record_failed(raw_line)
                        log_failure(all_logger, failed_logger, raw_line, f"Invalid phone: {e}", status="INVALID")
                        invalid_new += 1
                    continue

                if phone_text in seen_normalized:
                    skipped_dup += 1
                    continue
                seen_normalized.add(phone_text)

                if phone_text in done_phones:
                    skipped_done += 1
                    continue
                if phone_text in failed_lookup:
                    skipped_failed += 1
                    continue

                to_process.append(phone_text)

        seen_normalized.clear()

        if not to_process:
            info_msg = (
                f"Nothing new to process. Already in DB: {skipped_done} | "
                f"Previously failed: {skipped_failed} | Duplicates: {skipped_dup} | "
                f"New invalid: {invalid_new}"
            )
            print(f"[INFO] {info_msg}")
            all_logger.info("INFO BATCH | %s", info_msg)
            return

        if args.shuffle:
            random.shuffle(to_process)

        total = len(to_process)
        num_workers = min(args.workers, total)
        work_iter = iter(enumerate(to_process, start=1))
        iter_lock = threading.Lock()
        state_lock = threading.Lock()
        stop_event = threading.Event()
        counters = {"succeeded": 0, "failed": 0}

        start_msg = (
            f"Remaining: {total} | Skipped (DB: {skipped_done}, Failed: {skipped_failed}, "
            f"Duplicates: {skipped_dup}, Invalid: {invalid_new}) | "
            f"Workers: {num_workers} | Shuffle: {args.shuffle} | Delay: {args.delay}s"
        )
        all_logger.info("START BATCH | file=%s | %s", args.file, start_msg)

        use_dashboard = RICH_AVAILABLE and not args.no_dashboard
        dashboard = (
            QueryDashboard("BATCH", total, num_workers, args.db, args.delay, args.shuffle, orig_stdout)
            if use_dashboard else None
        )
        if not use_dashboard:
            print(f"[START] {start_msg}")

        tmp_ctx = tempfile.TemporaryDirectory(prefix="nq_batch_") if num_workers > 1 else None
        tmp_dir = tmp_ctx.name if tmp_ctx else None

        def worker(worker_id):
            raw_out, decoded_out = get_worker_io_paths(
                worker_id, num_workers, tmp_dir, args.out, args.decoded_out
            )
            tag = f"[W{worker_id}] " if num_workers > 1 else ""

            while not stop_event.is_set():
                with iter_lock:
                    item = next(work_iter, None)
                if item is None:
                    break

                idx, phone_text = item
                if dashboard:
                    dashboard.set_worker_state(worker_id, "Querying", phone_text)

                try:
                    ok, items, reason = process_one(phone_text, utc_offset, raw_out, decoded_out)
                    with state_lock:
                        if ok:
                            save_success(conn, phone_text, items, args.save_raw_json)
                            done_phones.add(phone_text)
                            counters["succeeded"] += 1
                            if dashboard:
                                dashboard.record_success(worker_id, idx, phone_text, len(items))
                            else:
                                print(f"{tag}[{idx}/{total}] [DONE] {phone_text} ({len(items)} records)")
                            log_success(all_logger, phone_text, len(items), worker_id=worker_id)
                        else:
                            record_failed(phone_text)
                            counters["failed"] += 1
                            if dashboard:
                                dashboard.record_failure(worker_id, idx, phone_text, reason, status="FAIL")
                            else:
                                print(f"{tag}[{idx}/{total}] [FAIL] {phone_text} -> {reason}")
                            log_failure(all_logger, failed_logger, phone_text, reason, status="FAIL", worker_id=worker_id)
                except Exception as e:
                    reason = f"{type(e).__name__}: {e}"
                    with state_lock:
                        record_failed(phone_text)
                        counters["failed"] += 1
                        if dashboard:
                            dashboard.record_failure(worker_id, idx, phone_text, reason, status="ERROR")
                        else:
                            print(f"{tag}[{idx}/{total}] [ERROR] {phone_text} -> {reason}")
                        log_failure(all_logger, failed_logger, phone_text, reason, status="ERROR", worker_id=worker_id)

                if not stop_event.is_set() and delay_range[1] > 0:
                    if dashboard:
                        dashboard.set_worker_state(worker_id, "Sleeping")
                    sleep_delay(delay_range, stop_event)

            if dashboard:
                dashboard.set_worker_state(worker_id, "Finished", "-")

        run_worker_pool(num_workers, worker, stop_event, all_logger, "BATCH", dashboard=dashboard)

        summary = f"Succeeded: {counters['succeeded']} | Failed: {counters['failed']} | New invalid: {invalid_new}"
        print(f"[SUMMARY] {summary}")
        all_logger.info("SUMMARY BATCH | %s", summary)
    finally:
        failed_fh.close()
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


def run_single_phone_mode(args, parser, conn, done_phones, utc_offset, all_logger, failed_logger):
    phone_text = args.phone
    if phone_text is None:
        phone_text = input("Enter phone: ").strip()
    try:
        phone_text = normalize_input_phone(phone_text)
    except ValueError as e:
        parser.error(str(e))

    if phone_text in done_phones:
        print(f"[SKIP] {phone_text} already exists in {args.db}")
        return 0

    try:
        ok, items, reason = process_one(phone_text, utc_offset, args.out, args.decoded_out)
        if ok:
            save_success(conn, phone_text, items, args.save_raw_json)
            print(f"[DONE] Saved {len(items)} records for {phone_text} to {args.db}")
            log_success(all_logger, phone_text, len(items))
            return 0
        else:
            existing_failed = set(read_unique_lines(args.failed_file))
            if phone_text not in existing_failed:
                ensure_parent_dir(args.failed_file)
                with open(args.failed_file, "a", encoding="utf-8") as f:
                    f.write(f"{phone_text}\n")
            print(f"[FAIL] {phone_text} -> {reason}")
            print(f"[INFO] raw response saved to {args.out}")
            log_failure(all_logger, failed_logger, phone_text, reason, status="FAIL")
            return 2
    except Exception as e:
        existing_failed = set(read_unique_lines(args.failed_file))
        if phone_text not in existing_failed:
            ensure_parent_dir(args.failed_file)
            with open(args.failed_file, "a", encoding="utf-8") as f:
                f.write(f"{phone_text}\n")
        reason = f"{type(e).__name__}: {e}"
        print(f"[ERROR] {phone_text} -> {reason}")
        log_failure(all_logger, failed_logger, phone_text, reason, status="ERROR")
        return 1


# =========================================================
# 7. دالة main الرئيسية
# =========================================================

def main():
    parser = build_arg_parser()
    args = parser.parse_args()

    utc_offset = parse_utc_offset(args.utc_offset, parser)
    delay_range = parse_delay(args.delay, parser)
    args.workers = parse_workers(args.workers, parser)

    if not args.no_dashboard and not RICH_AVAILABLE and (args.file or args.retry_failed):
        print("[INFO] Install 'rich' (pip install rich) to enable the live dashboard. Falling back to plain output.")

    try:
        conn = init_db(args.db)
    except RuntimeError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

    if args.init_db:
        print(f"[DONE] Database initialized successfully: {os.path.abspath(args.db)}")
        print("[INFO] Tables: phones (UNIQUE phone), records (FK phone_id -> phones.id) | View: records_view")
        conn.close()
        return

    all_logger, failed_logger = setup_loggers(args.log_file, args.failed_log_file)
    orig_stdout, orig_stderr = sys.stdout, sys.stderr
    sys.stdout = ThreadLocalOutputTee(orig_stdout)
    sys.stderr = ThreadLocalOutputTee(orig_stderr)
    exit_code = 0

    try:
        done_phones = load_done_phones(conn)

        if args.retry_failed:
            run_retry_failed_mode(args, conn, done_phones, utc_offset, delay_range, all_logger, failed_logger, orig_stdout)
        elif args.file:
            run_batch_file_mode(args, parser, conn, done_phones, utc_offset, delay_range, all_logger, failed_logger, orig_stdout)
        else:
            exit_code = run_single_phone_mode(args, parser, conn, done_phones, utc_offset, all_logger, failed_logger)
    finally:
        sys.stdout, sys.stderr = orig_stdout, orig_stderr
        close_loggers(all_logger, failed_logger)
        conn.close()

    if exit_code != 0:
        sys.exit(exit_code)
if __name__ == "__main__":
    main()