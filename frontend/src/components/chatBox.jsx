function ChatBox({messages}) {
    return (
        <section className="chat-box">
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