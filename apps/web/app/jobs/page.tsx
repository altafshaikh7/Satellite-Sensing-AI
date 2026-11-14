import {HistoryList} from "../../features/catalog";
import {PageHeader} from "../../components/ui";
export default function Page(){return <><PageHeader title="Durable jobs" description="Inspect execution state, cancel active work and retry eligible failures."/><HistoryList reports={false}/></>}
