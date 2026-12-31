// A8 商品列表/详情 hook：把 A5 的 /api/v1/items 与 /api/v1/items/{item_id} 接到 useApi。

import { apiFetch } from "../api/client";
import { A5_ENDPOINTS } from "../api/endpoints";
import { isItemOutArray } from "../api/guards";
import type { ItemOut } from "../types/api-types";
import type { UseApiResult } from "./useApi";
import { useApi } from "./useApi";

export function useItems(): UseApiResult<ItemOut[]> {
  return useApi<ItemOut[]>(
    (signal) => apiFetch(A5_ENDPOINTS.items, isItemOutArray, { signal }),
    [],
    { isEmpty: (items) => items.length === 0 },
  );
}

export function useItemDetail(itemId: string): UseApiResult<ItemOut> {
  const loader = (signal: AbortSignal) =>
    apiFetch(A5_ENDPOINTS.item(itemId), isSingleItem, { signal });
  return useApi<ItemOut>(loader, [itemId]);
}

function isSingleItem(value: unknown): value is ItemOut {
  return isItemOutArray([value]);
}
