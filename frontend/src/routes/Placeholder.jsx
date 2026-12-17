import { MENU } from './menu.js'

// 아직 만들지 않은 메뉴의 자리. 메뉴 목록(menu.js)의 설명을 보여 준다
function Placeholder({ path }) {
  const item = MENU.find((m) => m.path === path)
  return (
    <section className="todo-page">
      <h1 className="todo-title">
        <i className={`bi ${item.icon} me-2`} aria-hidden="true" />
        {item.label}
      </h1>
      <p className="todo-note">{item.note}</p>
      <p className="todo-status">아직 만들지 않은 화면입니다.</p>
    </section>
  )
}

export default Placeholder
