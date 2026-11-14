import {HistoryList} from "../../features/catalog";
import {PageHeader} from "../../components/ui";
export default function Page(){return <><PageHeader title="Analysis results" description="Reopen actual persisted results and inspect their evidence."/><HistoryList reports={false}/></>}
