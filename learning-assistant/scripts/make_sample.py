"""Generate the original sample study material (PDF + Markdown). Run: python scripts/make_sample.py"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).resolve().parents[1] / "sample_materials"
OUT.mkdir(exist_ok=True)

PAGES = [
    ("1. The TCP/IP Protocol Suite", [
        "The TCP/IP model organises Internet communication into four layers: link, internet, transport and application. Each layer offers a service to the layer above it and uses the service of the layer below. This separation lets us replace Ethernet with Wi-Fi, or HTTP with another application protocol, without redesigning everything else.",
        "Encapsulation. When an application sends data, the transport layer adds a TCP or UDP header and creates a segment. The internet layer adds an IP header and creates a packet. The link layer adds a frame header and a CRC trailer and creates a frame, which the physical layer transmits as bits. The receiver removes the headers in the opposite order.",
        "Addresses at each layer. A port number identifies the application process at the transport layer. An IP address identifies a host interface at the internet layer. A MAC address identifies a network interface on a single link. A web request therefore carries a destination port such as 80 or 443, a destination IP address, and the MAC address of the next hop.",
    ]),
    ("2. Transmission Control Protocol", [
        "TCP provides a reliable, ordered byte stream between two processes. Before data flows, TCP opens a connection with the three-way handshake. The client sends a SYN segment carrying its initial sequence number. The server answers with a SYN+ACK that carries its own initial sequence number and acknowledges the client's number plus one. The client completes the handshake with an ACK. Both sides now agree on sequence numbers.",
        "Reliability comes from sequence numbers, cumulative acknowledgements and retransmission. If an acknowledgement does not arrive before the retransmission timer expires, or if the sender sees three duplicate acknowledgements, the segment is sent again. The acknowledgement number always names the next byte the receiver expects.",
        "Congestion control. TCP keeps a congestion window called cwnd. In slow start the window doubles every round trip time until it reaches the slow start threshold, ssthresh. After that, congestion avoidance increases cwnd by one segment per round trip. On a timeout TCP sets ssthresh to half of cwnd and restarts from one segment. TCP Reno reacts to three duplicate acknowledgements by halving cwnd and continuing in congestion avoidance.",
    ]),
    ("3. IPv4 Addressing and Subnetting", [
        "An IPv4 address has 32 bits written as four decimal octets. The prefix length, written after a slash, tells how many leading bits identify the network. For 192.168.10.77/26 the first 26 bits are the network part and the last 6 bits identify the host. The subnet mask for /26 is 255.255.255.192.",
        "To find the network address, perform a bitwise AND of the address and the mask. In the last octet 77 is 01001101 and 192 is 11000000, so the AND is 01000000, which is 64. The network address is 192.168.10.64. The broadcast address sets all host bits to one, giving 192.168.10.127. The usable host range is 192.168.10.65 to 192.168.10.126, which is 62 hosts, because 2 to the power 6 is 64 and we subtract the network and broadcast addresses.",
        "Dividing a network. To split 192.168.10.0/24 into four equal subnets, borrow two host bits because 2 squared is 4. The new prefix is /26 and the block size is 64. The subnets begin at 192.168.10.0, 192.168.10.64, 192.168.10.128 and 192.168.10.192. With variable length subnet masking, the largest requirement is assigned first to keep the blocks aligned.",
    ]),
    ("4. The Domain Name System", [
        "The Domain Name System translates names such as www.example.com into IP addresses. It is a distributed, hierarchical database. At the top are the root servers. Below them are the top-level domain servers for .com, .org and country codes, and below those are the authoritative servers that hold the records of a particular organisation.",
        "Resolution. A host asks its configured recursive resolver. If the answer is not cached, the resolver asks a root server, which refers it to the .com server. The .com server refers it to the authoritative server for example.com, which returns the final A record. The resolver caches the answer for the time given by the record's TTL and returns it to the host. Queries normally use UDP port 53.",
        "Record types. An A record maps a name to an IPv4 address and an AAAA record maps it to an IPv6 address. A CNAME record defines an alias. An MX record names the mail server for a domain. An NS record names an authoritative name server.",
    ]),
    ("5. File Transfer Protocol", [
        "FTP uses two separate TCP connections. The control connection is opened by the client to server port 21 and stays open for the whole session. It carries commands such as USER, PASS, LIST, RETR and STOR and the server's numeric replies. A new data connection is created for each file transfer or directory listing, which is why FTP is called an out-of-band protocol.",
        "Active and passive modes. In active mode the client tells the server which port to use and the server opens the data connection from its port 20 back to the client. This often fails when the client is behind a firewall or NAT. In passive mode the client sends the PASV command, the server replies with an address and port, and the client opens the data connection itself. Passive mode is therefore preferred on modern networks.",
        "FTP sends user names and passwords in clear text, so secure alternatives such as SFTP, which runs over SSH, or FTPS, which runs over TLS, should be used whenever possible.",
    ]),
]


def make_pdf():
    ss = getSampleStyleSheet()
    h = ParagraphStyle("h", parent=ss["Heading1"], fontSize=17, spaceAfter=14)
    b = ParagraphStyle("b", parent=ss["BodyText"], fontSize=11, leading=16, spaceAfter=10)
    doc = SimpleDocTemplate(str(OUT / "CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.pdf"), pagesize=A4,
                            leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2.2 * cm, bottomMargin=2 * cm,
                            title="Computer Networks Study Notes (sample)", author="SYNAPSE sample material")
    story = [Paragraph("Computer Networks Study Notes (original sample)", ss["Title"]), Spacer(1, 12)]
    for i, (title, paras) in enumerate(PAGES):
        story.append(Paragraph(title, h))
        story += [Paragraph(p, b) for p in paras]
        if i < len(PAGES) - 1:
            story.append(PageBreak())
    doc.build(story)


def make_md():
    lines = ["# Computer Networks Study Notes (original sample)", ""]
    for title, paras in PAGES:
        lines += [f"## {title}", ""] + [p + "\n" for p in paras]
    (OUT / "CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    make_pdf()
    make_md()
    print("written to", OUT)
