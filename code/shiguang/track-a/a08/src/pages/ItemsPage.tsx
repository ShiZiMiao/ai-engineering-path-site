// A8 商品列表页：组合 useItems、StateView、ItemList；派生值“面议商品数”在渲染时计算，不另存 state。

import { ItemList } from "../components/ItemList";
import { StateView } from "../components/StateView";
import { useItems } from "../hooks/useItems";
import { navigate } from "../routes/Router";

export function ItemsPage() {
  const { state, reload } = useItems();
  const inPersonCount =
    state.status === "success"
      ? state.data.filter((item) => item.price_yuan === null).length
      : 0;
  return (
    <section aria-labelledby="items-heading">
      <h2 id="items-heading">商品列表</h2>
      <p role="status" aria-live="polite">
        {state.status === "success" ? `共 ${state.data.length} 件，其中面议 ${inPersonCount} 件` : ""}
      </p>
      <StateView
        state={state}
        onRetry={reload}
        renderData={(items) => (
          <ItemList
            items={items}
            loading={false}
            onSelect={(itemId) => navigate(`/items/${encodeURIComponent(itemId)}`)}
          />
        )}
      />
    </section>
  );
}
