"""Render a report exclusively from the authorized, persisted case snapshot."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
from functools import lru_cache
from decimal import Decimal, InvalidOperation
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, LongTable, TableStyle


def money(value, currency):
    try:
        number=Decimal(str(value))
        if not number.is_finite():
            return 'Unavailable'
        text=f'{number:,.2f}'
        if currency=='INR':
            whole,fraction=f'{number:.2f}'.split('.')
            sign='-' if whole.startswith('-') else ''
            whole=whole.lstrip('-')
            tail=whole[-3:]
            head=whole[:-3]
            groups=[]
            while head:
                groups.insert(0,head[-2:])
                head=head[:-2]
            return '\u20b9'+sign+','.join(groups+[tail])+'.'+fraction
        return f'{currency} {text}'
    except (InvalidOperation, ValueError, TypeError):
        return 'Unavailable'


def evidence_type(item):
    category=item.get('category')
    if category in ('mitigating','missing','verify'):
        return {'mitigating':'Potential mitigating context','missing':'Missing information',
                'verify':'Recommended verification'}[category]
    basis=item.get('basis')
    if basis=='observation': return 'Observed facts'
    if basis=='analyst': return 'Reported information'
    if basis=='model': return 'Model interpretation'
    if item.get('method')=='Bounded graph motif': return 'Suspicious indicators'
    return 'Derived calculations'


@lru_cache(maxsize=1)
def font():
    candidates = [
        (Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'), 0),
        (Path('C:/Windows/Fonts/Nirmala.ttc'), 0),
    ]
    for path, index in candidates:
        if path.exists():
            f = TTFont('MuleReport', str(path), subfontIndex=index)
            if 0x20b9 in f.face.charToGlyph:
                pdfmetrics.registerFont(f)
                return 'MuleReport'
    raise RuntimeError('A Unicode font supporting INR is required')


def render_case(case):
    face = font()
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                            topMargin=21*mm, bottomMargin=20*mm)
    green = colors.HexColor('#163D35')
    body = ParagraphStyle('body', fontName=face, fontSize=9, leading=14, spaceAfter=5,
                          textColor=colors.HexColor('#182B27'), splitLongWords=True)
    heading = ParagraphStyle('heading', parent=body, fontSize=13, leading=19,
                             textColor=green, spaceBefore=12, spaceAfter=6)
    story = []
    def p(text, style=body):
        return Paragraph(escape(str(text)).replace('\n', '<br/>'), style)
    def section(title):
        story.append(p(title, heading))
    def line(label, value):
        story.append(p(f'{label}: {value if value is not None else "Unavailable"}'))
    def table(rows):
        if not rows:
            return
        cells = [[p(v) for v in row] for row in rows]
        t = LongTable(cells, repeatRows=1, hAlign='LEFT',
                      colWidths=[doc.width/len(rows[0])]*len(rows[0]), splitByRow=1)
        t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#D8E8DF')),
            ('VALIGN',(0,0),(-1,-1),'TOP'),
            ('LINEBELOW',(0,0),(-1,0),0.7,green),
            ('LINEBELOW',(0,1),(-1,-1),0.25,colors.lightgrey),
            ('LEFTPADDING',(0,0),(-1,-1),4),
            ('RIGHTPADDING',(0,0),(-1,-1),4)]))
        story.append(t)
    b = case['body']
    section('Financial Investigation Report')
    line('Case reference', case['id'])
    line('Title', b.get('title'))
    line('Status / priority', f"{b.get('status')} / {b.get('priority')}")
    line('Created', case.get('created'))
    line('Last saved activity', max((r.get('created','') for r in case.get('audit',[])), default=case.get('created')))
    from datetime import datetime, timezone
    line('Generated UTC', datetime.now(timezone.utc).isoformat(timespec='seconds'))
    line('Dataset', case.get('dataset'))
    story.append(p('Synthetic demonstration · Human review required'))
    section('Executive summary')
    story.append(p('Findings below reflect the evidence saved with this case. No conclusion about intent is established.'))
    seen = set()
    for row in case.get('evidence', []):
        snap = row['body']
        data = snap.get('snapshot', {})
        if 'reported' in data:
            section('Financial summary · saved trace')
            cur = data.get('currency', '')
            for k, label in [('reported','Reported principal'),('attributable','Potentially attributable'),
                             ('unresolved','Unresolved principal'),('observed_volume','Observed movement')]:
                v = data.get(k)
                try:
                    val = money(v,cur) if v is not None else None
                except (TypeError, ValueError):
                    val = None
                line(label,val)
            story.append(p('Movement can include the same funds across multiple hops. Attribution is not recovery.'))
            reported=Decimal(str(data['reported']))
            attributable=Decimal(str(data['attributable']))
            line('Attribution coverage', f'{attributable/reported:.2%}' if reported else None)
            line('Direction', data.get('direction'))
            line('Allocation method', 'Strict chronological FIFO under unknown opening balances')
            line('Limitations', data.get('ambiguity'))
            table([['Terminal account','Allocated amount']] + [
                [v.get('account',v.get('node','Unavailable')),money(v.get('amount'),cur)]
                for v in data.get('terminals',[])])
        bundle = snap.get('assertions', {})
        grouped={}
        for item in bundle.get('items', []):
            key = item.get('id')
            if key in seen:
                continue
            seen.add(key)
            grouped.setdefault(evidence_type(item),[]).append(item)
        for title,items in grouped.items():
            section(title)
            for item in items:
                story.append(p(item.get('fact','')))
                story.append(p(f"Source: {item.get('source','')} {item.get('ref','')} · {item.get('method','')}"))
                if item.get('limitations'):
                    story.append(p(item['limitations']))
        events = data.get('timeline', [])
        if not events and data.get('links'):
            events=[dict(id=e.get('id'),ts=e.get('ts'),src=e.get('src'),dst=e.get('dst'),
                         amount=e.get('observed'),allocated=e.get('allocated'),
                         currency=data.get('currency')) for e in data['links']]
        if events:
            section('Transaction chronology')
            def source_time(ts):
                try: return datetime.fromtimestamp(float(ts),timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
                except (TypeError,ValueError,OverflowError,OSError): return 'Unavailable'
            table([['Reference','Source clock','Sender → receiver','Observed','Allocated']] + [
                [e.get('id'), source_time(e.get('ts')), f"{e.get('src')} → {e.get('dst')}",
                 money(e.get('amount'),e.get('currency')),
                 money(e.get('allocated'),e.get('currency')) if e.get('allocated') is not None else 'Unavailable']
                for e in events])
    section('Analyst review')
    for name in ('notes','decisions'):
        for item in case.get(name, []):
            v = item['body']
            story.append(p(f"{v.get('outcome', name)} · {v.get('reason', 'Unavailable')}"))
    if not case.get('notes') and not case.get('decisions'):
        story.append(p('No analyst notes or decisions saved.'))
    section('Methodology and limitations')
    story.append(p('This report was generated using synthetic demonstration data. Financial attribution represents an analytical allocation under documented assumptions. It does not establish criminal responsibility, legal ownership or guaranteed recovery of funds.'))
    def footer(canvas, doc):
        canvas.setFont(face,8)
        canvas.setFillColor(green)
        canvas.drawString(18*mm,A4[1]-13*mm,'MuleTrace AI · Financial investigation')
        canvas.drawString(18*mm,12*mm,'MuleTrace AI · Synthetic demonstration')
        canvas.drawRightString(A4[0]-18*mm,12*mm,f'Page {doc.page}')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()
