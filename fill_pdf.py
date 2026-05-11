"""
fill_pdf.py — fills the Octopus Divers Registration PDF.
output_path can be a file path string OR a BytesIO buffer.
"""
import io, base64
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject
from reportlab.pdfgen import canvas
from PIL import Image

def load_sig(b64_data_url):
    if not b64_data_url or not b64_data_url.startswith('data:'):
        return None
    raw = b64_data_url.split(',', 1)[1]
    img = Image.open(io.BytesIO(base64.b64decode(raw))).convert('RGBA')
    # Make white/near-white pixels transparent
    pixels = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = pixels[x, y]
            if r > 220 and g > 220 and b > 220:
                pixels[x, y] = (r, g, b, 0)
    return img

def sig_overlay(sig_img, x, y, w, h, pdf_w, pdf_h):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=(pdf_w, pdf_h))
    buf = io.BytesIO()
    sig_img.save(buf, format='PNG')
    buf.seek(0)
    c.drawImage(buf, x, y, width=w, height=h, mask='auto', preserveAspectRatio=True)
    c.save()
    packet.seek(0)
    return packet

def fill_pdf(data, input_path, output_path):
    full_name = (data.get('firstName','') + ' ' + data.get('lastName','')).strip()

    field_values = {
        'Name':           full_name,
        'Birth Date':     data.get('birthDate',''),
        'Nationality':    data.get('nationality',''),
        'ID or Passport #': data.get('passportNum',''),
        'Email':          data.get('email',''),
        'Mobile#':        data.get('mobile',''),
        'Hotel / Accommodation': data.get('hotel',''),
        'Room#':          data.get('roomNum',''),
        'Emergency Contact Phone Number': data.get('emergPhone',''),
        'Emergency Contact Name':         data.get('emergName',''),
        'Check In Date':  data.get('hotelCheckIn',''),
        'Check out Date': data.get('hotelCheckOut',''),
        'Fly back on':    data.get('flyBack',''),
        'Diving License Number (write 0000 for non divers )': data.get('licNum',''),
        'Diving Certificate Level': data.get('certLevel',''),
        'Total Number of Logged Dives (000 for Non Divers)': data.get('loggedDives',''),
        'Last dive Date': data.get('lastDive',''),
        'Organization':   data.get('diveOrg',''),
        'Insur':   '/On' if data.get('insurance') == 'Yes' else '/Off',
        'License': '/On',
    }

    reader = PdfReader(input_path)
    writer = PdfWriter()
    writer.append(reader)
    for page in writer.pages:
        writer.update_page_form_field_values(page, field_values)

    mid_buf = io.BytesIO()
    writer.write(mid_buf)
    mid_buf.seek(0)

    sig1_img = load_sig(data.get('signature1'))
    sig2_img = load_sig(data.get('signature2'))

    reader2 = PdfReader(mid_buf)
    writer2 = PdfWriter()
    writer2.append(reader2)

    pdf_w, pdf_h = 841.92, 595.44

    # Page 1 — signature in Name/Signature/Date row at bottom
    if sig1_img:
        ov = sig_overlay(sig1_img, 330, 24, 290, 23, pdf_w, pdf_h)
        writer2.pages[0].merge_page(PdfReader(ov).pages[0])

    # Page 2 — Standard Safe Diving Practices signature
    if sig1_img:
        ov = sig_overlay(sig1_img, 423, 27, 130, 17, pdf_w, pdf_h)
        writer2.pages[1].merge_page(PdfReader(ov).pages[0])

    # Page 3 — Medical questionnaire signature
    if sig2_img:
        ov = sig_overlay(sig2_img, 33, 101, 212, 14, pdf_w, pdf_h)
        writer2.pages[2].merge_page(PdfReader(ov).pages[0])

    if isinstance(output_path, io.BytesIO):
        writer2.write(output_path)
    else:
        with open(output_path, 'wb') as f:
            writer2.write(f)
