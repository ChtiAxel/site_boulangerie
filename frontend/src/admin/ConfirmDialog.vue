<script setup lang="ts">
import { nextTick, ref } from 'vue'

defineProps<{ title: string; confirmLabel?: string; busy?: boolean }>()
const emit = defineEmits<{ confirm: [] }>()

const dialog = ref<HTMLDialogElement | null>(null)
let trigger: HTMLElement | null = null

/** Opens the dialog; focus goes to « Annuler », and back to `from` when it closes. */
function open(from?: HTMLElement | null) {
  trigger = from ?? null
  const d = dialog.value
  if (!d) return
  if (typeof d.showModal === 'function') d.showModal()
  else d.setAttribute('open', '')
  void nextTick(() => d.querySelector<HTMLElement>('[data-cancel]')?.focus())
}

function close() {
  const d = dialog.value
  if (!d) return
  if (typeof d.close === 'function') d.close()
  else d.removeAttribute('open')
  onClosed()
}

// Fired by Escape and by close(): focus returns to the button that opened the dialog.
function onClosed() {
  if (trigger?.isConnected) trigger.focus()
  trigger = null
}

/** The row is gone: do not try to focus it. */
function forgetTrigger() {
  trigger = null
}

defineExpose({ open, close, forgetTrigger })
</script>

<template>
  <dialog ref="dialog" aria-labelledby="confirm-title" @close="onClosed">
    <form method="dialog" @submit.prevent>
      <h3 id="confirm-title">{{ title }}</h3>
      <slot />
      <div class="actions">
        <button type="button" class="admin-btn" data-cancel @click="close">
          Annuler
        </button>
        <button
          type="button"
          class="admin-btn danger"
          data-confirm
          :disabled="busy"
          @click="emit('confirm')"
        >
          {{ confirmLabel ?? 'Supprimer' }}
        </button>
      </div>
    </form>
  </dialog>
</template>

<style scoped>
dialog {
  width: min(92vw, 26rem);
  padding: var(--space-5);
  border: 2px solid var(--green);
  border-radius: var(--radius);
  background: var(--cream);
  color: var(--green);
}
dialog::backdrop {
  background: color-mix(in srgb, var(--green) 55%, transparent);
}
h3 {
  font-size: var(--text-lg);
}
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  justify-content: flex-end;
  margin-top: var(--space-4);
}
</style>
