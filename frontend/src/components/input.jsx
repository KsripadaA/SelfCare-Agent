import { useState } from "react"

function Input({onSend}) {
    /* Input Handling */
    const [message, setMessage] = useState("")

    function handleInput() {
        if (message.trim() === "") {
            return
        }

        onSend(message)
        setMessage("")
    }

    return (
        <section className="convo-box">
            <textarea
              placeholder="Describe your symptoms..."
              rows="4"
              value={message}
              onChange={(event) => setMessage(event.target.value)}
          />

          <button type="button" onClick={handleInput}>
            Submit
          </button>
        </section>
    )
}

export default Input