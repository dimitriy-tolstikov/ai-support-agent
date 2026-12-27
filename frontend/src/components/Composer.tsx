// демонстрирует: ввод сообщения + кнопка «Стоп» (прерывание SSE через AbortController)
import { useState } from "react";

interface Props {
  disabled: boolean;
  streaming: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
}

export default function Composer({ disabled, streaming, onSend, onStop }: Props) {
  const [text, setText] = useState("");

  const submit = () => {
    const value = text.trim();
    if (!value || disabled) return;
    onSend(value);
    setText("");
  };

  return (
    <div className="flex gap-2">
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            submit();
          }
        }}
        placeholder="Сообщение… (Enter — отправить)"
        rows={2}
        disabled={disabled}
        className="flex-1 resize-none rounded-xl border border-line p-3 text-sm shadow-sm focus:outline-none focus:ring-2 focus:ring-ring disabled:bg-substrate-2"
      />
      {streaming ? (
        <button
          onClick={onStop}
          className="self-end rounded-xl bg-danger px-5 py-2.5 text-sm text-white hover:bg-danger-hover"
        >
          Стоп
        </button>
      ) : (
        <button
          onClick={submit}
          disabled={disabled || !text.trim()}
          className="self-end rounded-xl bg-primary px-5 py-2.5 text-sm text-white hover:bg-primary-hover disabled:opacity-40"
        >
          Отправить
        </button>
      )}
    </div>
  );
}
