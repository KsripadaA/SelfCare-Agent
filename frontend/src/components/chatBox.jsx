import { useEffect, useRef } from "react"

function ChatBox({messages}) {
    /* This is for autoscolling the chatbox */
    const cbRef = useRef(null);

    useEffect(() => {
        cbRef.current?.scrollTo({
            top: cbRef.current.scrollHeight,
            behavior: 'smooth'
        });
    }, [messages]);

    return (
        <section className="chat-box" ref={cbRef}>
            {
                messages.map((message, index) => (
                    <div key={index} className={`message ${message.sender}`}>
                        {message.text}
                    </div>
                    )
                )
            }
        </section>
    )
}

export default ChatBox