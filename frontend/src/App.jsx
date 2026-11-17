import { useState } from 'react'
import './App.css'

import Header from './components/header'
import Input from './components/input'
import Description from './components/description'
import ChatBox from './components/chatBox'

function App() {
    const [messages, setMessages] = useState([
    {
      sender: 'agent',
      text: 'Hello! Welcome to SafeCare. How can I help you today?'
    }
  ])

    const [conversation, setConversation] = useState([])

    async function addMessage(text) {
    // Display user's message
    setMessages(previous => [
      ...previous,
      { sender: 'user', text: text }
    ])

    // Prepare conversation history
    const updatedConversation = [
      ...conversation,
      { role: 'user', content: text }
    ].slice(-12)

    setConversation(updatedConversation)

    try {
      const response = await fetch('https://localhost:8002/api/triage', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: text,
          conversation: conversation.slice(-12)
        })
      })

      if (!response.ok) {
        throw new Error('Unable to contact SafeCare.')
      }

      const data = await response.json()

      // Display agent response
      setMessages(previous => [
        ...previous,
        {
          sender: 'agent',
          text: data.explanation + '\n\n' + data.next_step
        }
      ])

      // Save assistant response for conversation history
      setConversation(previous => [
        ...previous,
        { role: 'assistant', content: data.explanation }
      ].slice(-12))

    } catch (error) {
      console.error(error)

      setMessages(previous => [
        ...previous,
        {
          sender: 'agent',
          text: 'Sorry, something went wrong. Please try again.'
        }
      ])
    }
  }

  return (
    <div className="app">
      <Header />
      {/* Main dashboard */}

      <main className="main-content">
        <Description />
        <ChatBox messages={messages} />
        <Input onSend={addMessage}/>
      </main>
    </div>
  )
}

export default App
