import {HistoryList} from "../../features/catalog";
import {PageHeader} from "../../components/ui";
export default function Page(){return <><PageHeader title="Reports & exports" description="Retrieve authorized JSON reports and open results for TIFF artifacts."/><HistoryList reports={true}/></>}
