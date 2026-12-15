"""Serve the pinned Next.js static export, including encoded Flight segment URLs."""
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from starlette.responses import RedirectResponse


class ExportedFrontend(StaticFiles):
    def __init__(self, directory):
        super().__init__(directory=directory,html=True,follow_symlink=False)
        self.flight={}
        # Next 16 encodes segment '/' as '.' in request filenames. Windows exports
        # retain nested directories. Map only actually built files, never arbitrary
        # dot replacement of user paths or fallback to a page's HTML.
        for file in Path(directory).rglob('*.txt'):
            parts=file.relative_to(directory).parts
            start=next((i for i,p in enumerate(parts) if p.startswith('__next')),None)
            if start is not None:
                alias='/'.join((*parts[:start],'.'.join(parts[start:])))
                target='/'.join(parts)
                if alias in self.flight and self.flight[alias]!=target:
                    # Vercel export copies a nested segment to its exact URL.
                    # Only accept that specific, byte-identical duplicate.
                    previous = self.flight[alias]
                    original = Path(directory) / previous
                    if (alias not in (previous, target)
                            or any(p.is_symlink() or p.is_junction()
                                   for item in (file, original)
                                   for p in (item, *item.parents) if p != Path(directory))
                            or original.read_bytes() != file.read_bytes()):
                        raise ValueError('Ambiguous exported Flight URL')
                    target = alias
                self.flight[alias]=target

    async def get_response(self,path,scope):
        normalized=path.replace('\\','/')
        if normalized=='favicon.ico' and (Path(self.directory)/'logo'/'ISRO logo.webp').is_file():
            return RedirectResponse('/logo/ISRO%20logo.webp')
        target=self.flight.get(normalized,normalized)
        response=await super().get_response(target,scope)
        if response.status_code==200 and (normalized in self.flight or normalized.endswith('index.txt')):
            response.headers['content-type']='text/x-component; charset=utf-8'
        if response.status_code==200 and normalized.endswith('.webp'):
            response.headers['content-type']='image/webp'
        return response
