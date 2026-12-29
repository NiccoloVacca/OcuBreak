from ocubreak.notifications import Action, PromptKind, prompt_actions


def enabled_actions(actions):
    return [action for action, enabled in actions if enabled]


def test_notice_offers_break_wait_remind_and_skip():
    actions = prompt_actions(PromptKind.NOTICE, can_skip=True, can_remind=True)
    assert [a for a, _ in actions] == [Action.BREAK_NOW, Action.WAIT, Action.REMIND, Action.SKIP]
    assert enabled_actions(actions) == [Action.BREAK_NOW, Action.WAIT, Action.REMIND, Action.SKIP]


def test_notice_disables_skip_and_remind_when_not_allowed():
    actions = prompt_actions(PromptKind.NOTICE, can_skip=False, can_remind=False)
    assert enabled_actions(actions) == [Action.BREAK_NOW, Action.WAIT]


def test_advisory_has_no_remind_button():
    actions = prompt_actions(PromptKind.ADVISORY, can_skip=True, can_remind=True)
    assert Action.REMIND not in [a for a, _ in actions]


def test_advisory_offers_break_skip_and_ignore():
    actions = prompt_actions(PromptKind.ADVISORY, can_skip=True, can_remind=False)
    assert [a for a, _ in actions] == [Action.BREAK_NOW, Action.SKIP, Action.IGNORE]


def test_advisory_skip_can_be_disabled():
    actions = prompt_actions(PromptKind.ADVISORY, can_skip=False, can_remind=False)
    assert enabled_actions(actions) == [Action.BREAK_NOW, Action.IGNORE]
