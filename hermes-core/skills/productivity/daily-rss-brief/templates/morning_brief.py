import urllib.request, xml.etree.ElementTree as ET, re

URL = 'USER_RSS_FEED_URL'
req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
resp = urllib.request.urlopen(req)
content = resp.read().decode('utf-8')
root = ET.fromstring(content)
items = root.findall('.//item')[:5]
lines = []
for it in items:
    t = it.find('title').text if it.find('title') is not None else ''
    l = it.find('link').text if it.find('link') is not None else ''
    d = it.find('description')
    s = d.text if d is not None else ''
    # Strip HTML tags from description
    s = re.sub(r'<[^>]+>', '', s).strip()
    # Filter out platform metadata lines (Article URL, Comments URL, Points, # Comments)
    lines_s = s.split('\n')
    filtered = []
    for line in lines_s:
        line = line.strip()
        if line and not line.startswith(('Article URL:', 'Comments URL:', 'Points:', '# Comments:')):
            filtered.append(line)
    s = ' '.join(filtered).strip()
    if not s:
        s = t[:30] + '...' if len(t) > 30 else t
    lines.append(f'{t}\n{s}\n{l}')
msg = '\n---\n'.join(lines)
print(msg)
