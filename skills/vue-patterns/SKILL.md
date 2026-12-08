---
name: vue-patterns
description: Vue 3 Composition API patterns with script setup, TypeScript, composables, Pinia, Vue Router, and component testing. Use when building, reviewing, or refactoring components, stores, or routing in Vue 3 projects.
---

# Vue Patterns

Vue 3 with `<script setup lang="ts">`, composables, and Pinia setup stores.

## When to use

- Writing or reviewing `.vue` single-file components
- Designing composables, Pinia stores, or router config
- Fixing reactivity bugs or performance issues in Vue 3 projects
- For browser-level tests see `e2e-testing`; for general rules see `coding-standards`

## Project structure

```text
src/
  api/          # API client and endpoint functions
  components/   # shared components (base/ for UI primitives)
  composables/  # useXxx.ts reusable logic
  pages/        # route-level components
  router/       # Vue Router config
  stores/       # Pinia stores
  types/        # shared TS types
  utils/        # pure functions
```

Naming: components `PascalCase.vue` with multi-word names; composables `useCamelCase.ts`; stores `useXxxStore`.

## Component anatomy

```vue
<script setup lang="ts">
// 1 imports  2 props/emits/model  3 composables/stores  4 state
// 5 computed  6 functions  7 watchers  8 lifecycle
import { computed, ref } from "vue";

interface Props {
  label: string;
  variant?: "primary" | "secondary";
  items: Item[];
}
const { label, variant = "primary", items } = defineProps<Props>(); // reactive in 3.5+

const emit = defineEmits<{
  select: [id: string];
  submit: [];
}>();

const query = defineModel<string>({ default: "" }); // v-model, Vue 3.4+

const filtered = computed(() =>
  items.filter((i) => i.name.toLowerCase().includes(query.value.toLowerCase()))
);
</script>

<template>
  <input v-model="query" :aria-label="label" />
  <ul>
    <li v-for="item in filtered" :key="item.id" @click="emit('select', item.id)">
      {{ item.name }}
    </li>
  </ul>
</template>

<style scoped>
/* scoped styles */
</style>
```

Rules:
- Type props and emits with TS generics; never mutate props, emit or use `defineModel`.
- Vue < 3.5: do not destructure `defineProps()` (loses reactivity); use `props.x` or `toRefs`.
- Vue 3.5+: destructured props are reactive, but watch them via a getter: `watch(() => count, ...)`.
- Boolean props read as predicates: `disabled`, `isOpen`, `hasError`.
- Split container components (fetch data, use stores) from presentational ones (props in, events out).
- Template refs: `useTemplateRef<HTMLInputElement>("input")` (3.5+). Accessible IDs: `useId()`.

## Reactivity

| Need | Use |
|------|-----|
| Primitive or replaceable value | `ref()` |
| Derived value | `computed()` (never mutate inside) |
| Large object replaced wholesale | `shallowRef()` |
| Side effect on change | `watch(source, cb)`; `watchEffect` for auto-tracked deps |

- Prefer `ref()` over `reactive()`; reassigning a `reactive` object breaks reactivity, and destructuring it loses it (use `toRefs`).
- Clean up async watchers to avoid races:

```ts
watch(userId, async (id) => {
  const controller = new AbortController();
  onWatcherCleanup(() => controller.abort()); // 3.5+; older: third arg onCleanup
  user.value = await fetchUser(id, { signal: controller.signal });
});
```

## Composables

```ts
// composables/useDebounce.ts
import { readonly, ref, toValue, watch, onUnmounted, type MaybeRefOrGetter, type Ref } from "vue";

export function useDebounce<T>(source: MaybeRefOrGetter<T>, delay = 300) {
  const debounced = ref(toValue(source)) as Ref<T>;
  let timer: ReturnType<typeof setTimeout> | undefined;
  watch(() => toValue(source), (v) => {
    clearTimeout(timer);
    timer = setTimeout(() => (debounced.value = v), delay);
  });
  onUnmounted(() => clearTimeout(timer));
  return readonly(debounced);
}
```

- Name starts with `use`; accept `MaybeRefOrGetter` inputs and normalize with `toValue()`.
- Return refs/computeds (an object of refs), not plain values.
- Clean up timers, listeners, and subscriptions in `onUnmounted` / watcher cleanup.
- No module-scope mutable state unless you intentionally want a shared singleton.
- Composables replace mixins; never add mixins in Vue 3 code.

## State management

| Scope | Tool |
|-------|------|
| Local to one component | `ref` / `computed` |
| Parent to child | props + emits / `defineModel` |
| Subtree config (theme, form context) | `provide` / `inject` with typed `InjectionKey` |
| Global, shared app state | Pinia store |
| Server data with caching | a fetch composable or TanStack Query |

```ts
// stores/useCartStore.ts
export const useCartStore = defineStore("cart", () => {
  const items = ref<CartItem[]>([]);
  const isLoading = ref(false);
  const error = ref<string | null>(null);

  const total = computed(() => items.value.reduce((s, i) => s + i.price * i.quantity, 0));

  async function addItem(productId: string) {
    isLoading.value = true;
    error.value = null;
    try {
      const product = await fetchProduct(productId);
      const existing = items.value.find((i) => i.id === product.id);
      if (existing) existing.quantity++;
      else items.value.push({ ...product, quantity: 1 });
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to add item";
    } finally {
      isLoading.value = false;
    }
  }

  return { items, isLoading, error, total, addItem };
});
```

- Prefer setup stores; return every piece of state so devtools and SSR see it.
- Destructure state with `storeToRefs(store)`; call actions directly from the store.
- Mutate through actions; every async action handles loading, success, and error.

## Vue Router

```ts
const routes: RouteRecordRaw[] = [
  {
    path: "/users/:id",
    name: "user-detail",
    component: () => import("@/pages/UserDetail.vue"), // lazy-load
    props: true,
    meta: { requiresAuth: true },
  },
];

router.beforeEach((to) => {
  const auth = useAuthStore();
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: "login", query: { redirect: to.fullPath } };
  }
});
```

- Navigate by route name, not hardcoded paths.
- When params change on the same component, react to them: `watch(() => route.params.id, load, { immediate: true })`, or take them as props.
- Augment `RouteMeta` in a `.d.ts` file for typed `meta`.

## Templates

- `v-for` always has a stable `:key` (an ID, never the index for reorderable lists).
- Never put `v-if` and `v-for` on the same element; filter in a `computed`.
- `v-show` for frequent toggles, `v-if` for rarely shown or expensive content.
- Avoid `v-html` with user content (XSS); sanitize with DOMPurify if unavoidable.
- Keep template expressions simple; move logic to computeds.

## Performance

- Lazy-load routes and heavy components (`defineAsyncComponent`).
- `shallowRef` for big immutable data; `v-memo` / `v-once` for static or rarely changing list rows.
- `<KeepAlive :max="10">` for expensive toggled views.
- Virtualize long lists instead of rendering thousands of rows.

## Testing

Vitest + Vue Test Utils for components, `@pinia/testing` for stores, Playwright for E2E.

```ts
import { mount } from "@vue/test-utils";
import { createTestingPinia } from "@pinia/testing";
import UserCard from "./UserCard.vue";

it("renders the name and emits select", async () => {
  const wrapper = mount(UserCard, {
    props: { user: { id: "1", name: "Alice" } },
    global: { plugins: [createTestingPinia()] },
  });
  expect(wrapper.text()).toContain("Alice");
  await wrapper.get("button").trigger("click");
  expect(wrapper.emitted("select")?.[0]).toEqual(["1"]);
});
```

Test behavior (rendered output, emitted events), not internal state. Use `data-testid` for selectors that must survive refactors.

## Anti-patterns

| Don't | Do instead |
|-------|------------|
| Options API or mixins in new code | `<script setup>` + composables |
| Mutate props | Emit events or `defineModel` |
| Index as key on dynamic lists | Stable IDs |
| `reactive()` for state you reassign | `ref()` |
| Watchers or listeners without cleanup | `onWatcherCleanup` / `onUnmounted` |
| API calls inside presentational components | Fetch in a container, page, or store |
| Destructure a Pinia store directly | `storeToRefs(store)` |

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
