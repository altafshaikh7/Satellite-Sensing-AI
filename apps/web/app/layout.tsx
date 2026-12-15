import './style.css';
import './reference.css';
import '../features/analysis.css';
import {SessionProvider} from '../components/session';
import {AppShell} from '../components/shell';
export const metadata = {title:'SatQuery AI | Earth observation workspace',description:'Traceable satellite raster processing and capability-aware analysis',icons:{icon:'/logo/ISRO%20logo.webp'}};
export default function Layout({children}:{children:React.ReactNode}) {return <html lang="en"><body><SessionProvider><AppShell>{children}</AppShell></SessionProvider></body></html>}
