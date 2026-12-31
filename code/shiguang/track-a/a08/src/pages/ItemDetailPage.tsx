// A8 商品详情页：itemId 来自路由参数；先用 A7 的 ITEM_ID_PATTERN 做格式提前提示，
// 格式合法才请求（SP999 是构造的不存在编号，404 not_found 由 A5 返回，交给 ErrorBanner 显示）；
// 依赖变化自动重新请求并在清理时取消旧请求。

import { StateView } from "../components/StateView";
import { useItemDetail } from "../hooks/useItems";
import type { ItemOut } from "../types/api-types";
import { ITEM_ID_PATTERN } from "../types/form-types";

function priceText(item: ItemOut): string {
  return item.price_yuan === null ? "面议" : `${item.price_yuan} 元`;
}

export interface ItemDetailPageProps {
  itemId: string;
}

export function ItemDetailPage({ itemId }: ItemDetailPageProps) {
  if (!ITEM_ID_PATTERN.test(itemId)) {
    return (
      <section aria-labelledby="detail-heading">
        <h2 id="detail-heading">商品详情</h2>
        <p role="alert">item_id 须匹配 SP 加三位数字（如 SP001）</p>
      </section>
    );
  }
  return <ItemDetailContent itemId={itemId} />;
}

function ItemDetailContent({ itemId }: ItemDetailPageProps) {
  const { state, reload } = useItemDetail(itemId);
  return (
    <section aria-labelledby="detail-heading">
      <h2 id="detail-heading">商品详情</h2>
      <StateView
        state={state}
        onRetry={reload}
        renderData={(item) => (
          <dl>
            <dt>编号</dt>
            <dd>{item.item_id}</dd>
            <dt>标题</dt>
            <dd>{item.title}</dd>
            <dt>成色</dt>
            <dd>{item.condition}</dd>
            <dt>分类</dt>
            <dd>{item.category}</dd>
            <dt>价格</dt>
            <dd>{priceText(item)}</dd>
          </dl>
        )}
      />
    </section>
  );
}
