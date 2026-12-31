// A8 商品列表组件：props 来自 A7 的 ItemListProps；列表用稳定 item_id 做 key；price_yuan 为 null 显示“面议”。
// 所有文本由 JSX 默认转义，不注入原始 HTML。

import type { ItemOut } from "../types/api-types";
import type { ItemListProps } from "../types/props-types";

function priceText(item: ItemOut): string {
  return item.price_yuan === null ? "面议" : `${item.price_yuan} 元`;
}

export function ItemList({ items, loading, onSelect }: ItemListProps) {
  if (loading) {
    return <p aria-busy="true">加载中…</p>;
  }
  if (items.length === 0) {
    return <p>暂无商品</p>;
  }
  return (
    <ul aria-label="商品列表">
      {items.map((item) => (
        <li key={item.item_id}>
          <span>{item.item_id}</span>
          <span>{item.title}</span>
          <span>{item.condition}</span>
          <span>{item.category}</span>
          <span>{priceText(item)}</span>
          {onSelect ? (
            <button type="button" onClick={() => onSelect(item.item_id)}>
              查看详情
            </button>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
