import { useEffect } from 'react'
import { createPortal } from 'react-dom'

export default function Modal({ open, onClose, title, children, maxWidth = 'max-w-lg' }) {
  useEffect(() => {
    if (open) document.body.style.overflow = 'hidden'
    else document.body.style.overflow = ''
    return () => { document.body.style.overflow = '' }
  }, [open])

  if (!open) return null

  return createPortal(
    // tabletop / book: on a half-folded foldable (Chromium) keep the dialog in
    // one half instead of across the fold - the top half when folded like a
    // laptop, the left half when folded like a book.
    <div className="fixed inset-0 z-[9999] flex items-center justify-center p-2 md:p-4 animate-fade-in tabletop:items-start book:justify-end" onClick={onClose}>
      <div className="fixed inset-0 bg-black/40" />
      <div
        className={`relative bg-white rounded-xl shadow-modal ${maxWidth} max-h-[min(92dvh,var(--fold-max-h))] md:max-h-[min(80dvh,var(--fold-max-h))] overflow-y-auto p-4 md:p-6 animate-fade-in-up`}
        style={{ width: 'min(100%, var(--fold-max-w))' }}
        onClick={e => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4 gap-3">
          <h3 className="text-base md:text-lg font-bold text-gray-900 min-w-0 truncate">{title}</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl leading-none flex-shrink-0">&times;</button>
        </div>
        {children}
      </div>
    </div>,
    document.body
  )
}
