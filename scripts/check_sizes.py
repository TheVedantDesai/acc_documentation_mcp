import os, glob
files = glob.glob('../data/_autodesk_docs/*.md')
sizes = [os.path.getsize(f) for f in files]
print(f'Total files: {len(files)}')
print(f'Avg size: {sum(sizes)/len(sizes):.0f} bytes ({sum(sizes)/len(sizes)/1024:.1f} KB)')
print(f'Max size: {max(sizes)} bytes ({max(sizes)/1024:.1f} KB)')
print(f'Min size: {min(sizes)} bytes')
print(f'Files over 5000 bytes: {sum(1 for s in sizes if s > 5000)}')
print(f'Files over 8000 bytes: {sum(1 for s in sizes if s > 8000)}')
print(f'Files over 15000 bytes: {sum(1 for s in sizes if s > 15000)}')
