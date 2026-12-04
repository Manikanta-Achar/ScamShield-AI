import { useState } from 'react';
import { Info } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export default function EvidenceHighlight({ text, evidence }) {
  const { t } = useTranslation(); const [selected,setSelected] = useState(null);
  const ranges = [];
  for (const item of evidence) {
    if (!item.phrase) continue;
    let start = 0, position;
    while ((position = text.toLocaleLowerCase().indexOf(item.phrase.toLocaleLowerCase(),start)) !== -1) {
      const end = position+item.phrase.length;
      if (!ranges.some(r => position < r.end && end > r.start)) ranges.push({start:position,end,item});
      start = end;
    }
  }
  const content = []; let cursor = 0;
  for (const range of ranges.sort((a,b) => a.start-b.start)) {
    content.push(text.slice(cursor,range.start));
    content.push(<button className="evidence-mark" key={range.start} aria-pressed={selected === range.item} onClick={() => setSelected(range.item)}>{text.slice(range.start,range.end)}</button>);
    cursor = range.end;
  }
  content.push(text.slice(cursor));
  return <><p className="evidence-hint">{t('evidenceHint')}</p><div className="evidence-text">{content}</div>{selected && <div className="evidence-explanation" role="status"><Info size={17} /><div><strong>{selected.label}</strong><p>{selected.explanation}</p></div></div>}</>;
}
