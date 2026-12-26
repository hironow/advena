"use client";

import React, { memo, useCallback } from "react";
import type { RadioShow, RadioShowBook } from "@/lib/firestore/generated/entity_radio_show";

interface BookTitleProps {
  book: RadioShowBook;
  onSelect: (book: RadioShowBook) => void;
}

function BookTitleComponent({ book, onSelect }: BookTitleProps) {
  return (
    <div
      onClick={() => onSelect(book)}
      className="w-36 cursor-pointer transition-transform duration-200 hover:scale-105"
    >
      <p className="text-center text-sm font-medium text-gray-800">{book.title}</p>
    </div>
  );
}

export const BookTitle = memo(BookTitleComponent);

export function Bookshelf({ radioShow }: { radioShow?: RadioShow }) {
  const books = radioShow?.books || [];

  const handleSelectBook = useCallback((_book: RadioShowBook) => {
    // console.log('Selected book:', book.url);
    // 必要に応じて外部リンクへの遷移処理などを追加
  }, []);

  return (
    // sticky で画面上部に固定（固定しない場合はクラスを削除してください）
    <div className="sticky top-0 bg-white z-10 overflow-x-auto">
      <div className="flex space-x-4 px-4 py-2">
        {books.map((book) => (
          <div key={book.url} className="flex-shrink-0">
            <BookTitle book={book} onSelect={handleSelectBook} />
          </div>
        ))}
      </div>
    </div>
  );
}
