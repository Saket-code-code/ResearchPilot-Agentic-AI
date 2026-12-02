from researchpilot.tools import CalculatorTool


def test_calculator_basic_math():
    result = CalculatorTool().calculate("(12 + 8) * 2")
    assert result.ok
    assert result.data["result"] == 40


def test_calculator_rejects_code():
    result = CalculatorTool().calculate("__import__('os').system('echo unsafe')")
    assert not result.ok
