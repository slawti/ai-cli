import io
import unittest
from threading import Event
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from rich.console import Console

from ai_cli import chat, tui


class ChatTests(unittest.TestCase):
    def test_stream_delivers_text_and_usage_and_closes(self):
        usage = {"prompt_tokens": 3}
        text_chunk = SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="Hi"))])
        usage_chunk = SimpleNamespace(choices=[], usage=usage)
        stream = MagicMock()
        stream.__iter__.return_value = iter([text_chunk, usage_chunk])
        client = Mock()
        client.chat.completions.create.return_value = stream

        self.assertEqual(list(chat.iter_stream_chunks(client, "model", [])), [("Hi", None), (None, usage)])
        client.chat.completions.create.assert_called_once_with(model="model", messages=[], stream=True)
        stream.close.assert_called_once_with()

    def test_stream_closes_on_cancel_or_iterator_error(self):
        def chunks():
            yield SimpleNamespace(choices=[])
            raise RuntimeError("disconnected")

        for cancel in (False, True):
            with self.subTest(cancel=cancel):
                stream = MagicMock()
                stream.__iter__.return_value = chunks()
                client = Mock()
                client.chat.completions.create.return_value = stream
                cancelled = Event()
                if cancel:
                    cancelled.set()
                    self.assertEqual(list(chat.iter_stream_chunks(client, "model", [], cancelled)), [])
                else:
                    with self.assertRaisesRegex(RuntimeError, "disconnected"):
                        list(chat.iter_stream_chunks(client, "model", [], cancelled))
                stream.close.assert_called_once_with()

    def test_export_keeps_visible_turns_in_order_and_omits_system_prompt(self):
        messages = [
            {"role": "system", "content": "private prompt"},
            {"role": "user", "content": "question"},
            {"role": "assistant", "content": "answer"},
        ]
        text = chat.build_export_text(messages, "model")
        self.assertIn("Model: `model`", text)
        self.assertIn("## You\n\nquestion\n\n## AI\n\nanswer", text)
        self.assertNotIn("private prompt", text)

    def test_export_write_failure_does_not_report_success(self):
        messages = [{"role": "user", "content": "question"}]
        output = io.StringIO()
        console = Console(file=output, force_terminal=False)
        app = SimpleNamespace(messages=messages, model="model", _notice=Mock())

        with patch("pathlib.Path.write_text", side_effect=PermissionError("denied")) as write:
            chat.save_conversation(console, messages, "model", "inline")
            tui.AiCliApp._do_save(app, "fullscreen")

        self.assertEqual(write.call_count, 2)
        self.assertIn("Failed to save conversation: denied", output.getvalue())
        self.assertNotIn("Conversation saved", output.getvalue())
        app._notice.assert_called_once_with("save failed: denied", "notice-red")

    def test_fullscreen_cancel_or_error_discards_only_pending_turn(self):
        prior = [{"role": "system", "content": "prompt"}, {"role": "assistant", "content": "prior reply"}]
        for finish in (tui.AiCliApp._finish_cancelled, tui.AiCliApp._finish_error):
            with self.subTest(handler=finish.__name__):
                app = SimpleNamespace(
                    generating=True,
                    messages=[*prior, {"role": "user", "content": "pending"}],
                    _history_view=Mock(),
                    _scroll_bottom=Mock(),
                    _notice=Mock(),
                    _refresh_chrome=Mock(),
                )
                spinner = Mock()
                finish(app, Mock(), spinner, "interrupted")
                self.assertFalse(app.generating)
                self.assertEqual(app.messages, prior)
                spinner.remove.assert_called_once_with()
