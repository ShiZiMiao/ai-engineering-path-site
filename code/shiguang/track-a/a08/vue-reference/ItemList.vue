<!--
对照参考（Vue 3 Composition API），不运行、不构建、不验收。
与 A8 React 的 src/components/ItemList.tsx 对照：函数组件 + JSX ↔ SFC 模板 + <script setup lang="ts">；
props 形状直接复用 src/types/props-types.ts 的 ItemListProps；computed 派生“面议商品数”；
模板默认转义与 JSX 一样，不注入原始 HTML。
-->
<script setup lang="ts">
import { computed } from "vue";

import type { ItemListProps } from "../src/types/props-types";

const props = defineProps<ItemListProps>();

const inPersonCount = computed(
  () => props.items.filter((item) => item.price_yuan === null).length,
);

function priceText(priceYuan: number | null): string {
  return priceYuan === null ? "面议" : `${priceYuan} 元`;
}
</script>

<template>
  <p v-if="props.loading" aria-busy="true">加载中…</p>
  <p v-else-if="props.items.length === 0">暂无商品</p>
  <div v-else>
    <p>共 {{ props.items.length }} 件，其中面议 {{ inPersonCount }} 件</p>
    <ul aria-label="商品列表">
      <li v-for="item in props.items" :key="item.item_id">
        <span>{{ item.item_id }}</span>
        <span>{{ item.title }}</span>
        <span>{{ priceText(item.price_yuan) }}</span>
        <button
          v-if="props.onSelect"
          type="button"
          @click="props.onSelect(item.item_id)"
        >
          查看详情
        </button>
      </li>
    </ul>
  </div>
</template>
