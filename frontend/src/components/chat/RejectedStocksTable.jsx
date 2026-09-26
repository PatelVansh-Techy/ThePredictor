import { ExternalLink, FilterX } from 'lucide-react';

export default function RejectedStocksTable({ rows = [] }) {
  if (!rows.length) return null;

  return (
    <div className="rejected-table-wrap">
      <div className="stock-cards-heading text-rose-400">
        <FilterX size={13} className="text-rose-400 mr-1 inline" />
        Stocks That Did Not Pass Screening ({rows.length})
      </div>
      <table className="rejected-table">
        <thead>
          <tr>
            <th>Symbol</th>
            <th>Name</th>
            <th>Market Cap</th>
            <th>Promoter %</th>
            <th>Rejection Reason</th>
            <th>Details</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.symbol}>
              <td>
                <strong className="text-cream-text">{row.symbol}</strong>
              </td>
              <td>{row.name}</td>
              <td>{row.marketCap}</td>
              <td>{row.promoter}</td>
              <td className="reason-cell text-rose-300/80">{row.reason}</td>
              <td>
                <a
                  href={row.screenerUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-amber-300 hover:text-amber-200"
                >
                  View Details <ExternalLink size={10} />
                </a>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
