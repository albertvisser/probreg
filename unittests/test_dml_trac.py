"""unittests for ./probreg/dml_trac.py
"""
import types
import pytest
from probreg import dml_trac as testee


def test_getsql(monkeypatch, capsys):
    """unittest for dml_trac.getsql
    """
    def mock_exec(*args):
        print('connection.execute with args', args)
        raise ValueError('qqq')
    def mock_exec_2(*args):
        print('connection.execute with args', args)
        raise testee.sql.ProgrammingError('qqq')
    def mock_exec_3(*args):
        print('connection.execute with args', args)
        raise testee.sql.OperationalError('qqq')
    def mock_exec_4(*args):
        print('connection.execute with args', args)
        return ['result']
    con = types.SimpleNamespace(execute=mock_exec)
    with pytest.raises(ValueError) as e:
        testee.getsql(con, 'cmd')
    assert str(e.value) == "qqq"
    assert capsys.readouterr().out == "connection.execute with args ('cmd', ())\n"
    con.execute=mock_exec_2
    with pytest.raises(testee.DataError) as e:
        testee.getsql(con, 'cmd')
    assert str(e.value) == "qqq"
    assert capsys.readouterr().out == "connection.execute with args ('cmd', ())\n"
    con.execute=mock_exec_3
    with pytest.raises(testee.DataError) as e:
        testee.getsql(con, 'cmd')
    assert str(e.value) == "qqq"
    assert capsys.readouterr().out == "connection.execute with args ('cmd', ())\n"
    con.execute=mock_exec_4
    assert testee.getsql(con, 'cmd') == ["result"]
    assert capsys.readouterr().out == "connection.execute with args ('cmd', ())\n"
    assert testee.getsql(con, 'cmd', 'args') == ["result"]
    assert capsys.readouterr().out == "connection.execute with args ('cmd', 'args')\n"


def test_get_acties(monkeypatch, capsys):
    """unittest for dml_trac.get_acties
    """
    def mock_connect(*args):
        print('called sqlite.connect with args', args)
        return 'connection'
    def mock_get(*args):
        print("called getsql with args", args)
        return []
    def mock_get_2(*args):
        print("called getsql with args", args)
        return [(1, 1000000, 'xxx', 'yyy', 2000000, 'zzz', 'qqq')]
    class MockDateTime:
        def fromtimestamp(arg):
            print(f"called datetime.datetime.fromtimestamp with arg {arg}")
            return origdatetime(1, 1, int(arg))
    monkeypatch.setattr(testee.sql, 'connect', mock_connect)
    monkeypatch.setattr(testee, 'getsql', mock_get)
    origdatetime = testee.dt.datetime
    monkeypatch.setattr(testee.dt, 'datetime', MockDateTime)
    # 65-141
    assert testee.get_acties('naam') == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket', [])\n")
    assert testee.get_acties('naam', {}, 'xxx', 'yyy') == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket', [])\n")
    assert testee.get_acties('naam', {'id': 'xxx', 'idlt': 'yyy', 'idgt': 'zzz'}) == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where (id > ? xxx id < ?)', ['zzz', 'yyy'])\n")
    assert testee.get_acties('naam', {'id': 'xxx', 'idgt': 'zzz'}) == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where id > ?', ['zzz'])\n")
    assert testee.get_acties('naam', {'id': 'xxx', 'idlt': 'yyy'}) == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where id < ?', ['yyy'])\n")
    with pytest.raises(testee.DataError) as e:
        assert testee.get_acties('naam', {'id': 'xxx'}) == []
    assert str(e.value) == 'Foutieve combinatie van selectie-argumenten opgegeven'
    assert capsys.readouterr().out == ""
    # 91-100, 103-112, 115-116, 118, 134-139
    assert testee.get_acties('naam', {'soort': ['xxx']}) == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where type = ?', ['xxx'])\n")
    assert testee.get_acties('naam', {'soort': ['xxx', 'yyy']}) == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where type in (?,?)', ['xxx', 'yyy'])\n")
    # 103-112, 115-116, 118, 134-139
    assert testee.get_acties('naam', {'status': ['xxx']}) == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where status = ?', ['xxx'])\n")
    assert testee.get_acties('naam', {'status': ['xxx', 'yyy']}) == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where status in (?,?)', ['xxx', 'yyy'])\n")
    # 115-116, 118, 134-139
    assert testee.get_acties('naam', {'titel': 'xxx'}) == []
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where summary like ?', ['%xxx%'])\n")
    # 118, 134-139
    with pytest.raises(testee.DataError) as e:
        assert testee.get_acties('naam', {'qqq': 'xxx'}) == []
    assert str(e.value) == 'Foutief selectie-argument opgegeven'
    # 134-139
    monkeypatch.setattr(testee, 'getsql', mock_get_2)
    sel = {'idlt': 'yyy', 'soort': ['zzz'], 'status': ['qqq'], 'titel': 'xxx'}
    assert testee.get_acties('naam', sel) == [
            ['   1', '01-01-0001 00:00:00', 'xxx', 'yyy', '02-01-0001 00:00:00',
             'zzz', 'qqq', '', '']]
    assert capsys.readouterr().out == (
            f"called sqlite.connect with args ('{testee.DBLOC}',)\n"
            "called getsql with args"
            " ('connection', 'select id, time, type, status, changetime, component, summary"
            " from ticket where id < ? and type = ? and status = ? and summary like ?',"
            " ['yyy', 'zzz', 'qqq', '%xxx%'])\n"
            "called datetime.datetime.fromtimestamp with arg 1.0\n"
            "called datetime.datetime.fromtimestamp with arg 2.0\n")

class TestSettings:
    """unittests for dml_trac.Settings
    """
    def setup_testobj(self, monkeypatch, capsys):
        """stub for dml_trac.Settings object

        create the object skipping the normal initialization
        intercept messages during creation
        return the object so that other methods can be monkeypatched in the caller
        """
        def mock_init(self, *args):
            "stub"
            print('called Settings.__init__ with args', args)
        monkeypatch.setattr(testee.Settings, '__init__', mock_init)
        testobj = testee.Settings()
        assert capsys.readouterr().out == 'called Settings.__init__ with args ()\n'
        return testobj

    def test_init(self):
        """unittest for Settings.__init__
        """
        testobj = testee.Settings()
        assert testobj.kop == testee.kopdict
        assert testobj.stat == testee.statdict
        assert testobj.cat == testee.catdict
        assert testobj.imagecount == 0
        assert testobj.startitem == ''
        assert testobj.naam == ''
        testobj = testee.Settings("xxx")
        assert testobj.kop == testee.kopdict
        assert testobj.stat == testee.statdict
        assert testobj.cat == testee.catdict
        assert testobj.imagecount == 0
        assert testobj.startitem == ''
        assert testobj.naam == 'xxx'

    # def _test_read(self, monkeypatch, capsys):
    #     """unittest for Settings.read
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj.read() == "expected_result"
    #     assert capsys.readouterr().out == ("")

    # def _test__read(self, monkeypatch, capsys):
    #     """unittest for Settings._read
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj._read(con) == "expected_result"
    #     assert capsys.readouterr().out == ("")

    # def _test_write(self, monkeypatch, capsys):
    #     """unittest for Settings.write
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj.write(srt) == "expected_result"
    #     assert capsys.readouterr().out == ("")

    # def _test__write_existing(self, monkeypatch, capsys):
    #     """unittest for Settings._write_existing
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj._write_existing(con, srt) == "expected_result"
    #     assert capsys.readouterr().out == ("")

    # def _test__write_new(self, monkeypatch, capsys):
    #     """unittest for Settings._write_new
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj._write_new(con, srt) == "expected_result"
    #     assert capsys.readouterr().out == ("")

    # def _test_get_statusid(self, monkeypatch, capsys):
    #     """unittest for Settings.get_statusid
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj.get_statusid(waarde) == "expected_result"
    #     assert capsys.readouterr().out == ("")

    # def _test_get_soortid(self, monkeypatch, capsys):
    #     """unittest for Settings.get_soortid
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj.get_soortid(waarde) == "expected_result"
    #     assert capsys.readouterr().out == ("")

    # def _test_get_statustext(self, monkeypatch, capsys):
    #     """unittest for Settings.get_statustext
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj.get_statustext(waarde) == "expected_result"
    #     assert capsys.readouterr().out == ("")

    # def _test_get_soorttext(self, monkeypatch, capsys):
    #     """unittest for Settings.get_soorttext
    #     """
    #     testobj = self.setup_testobj(monkeypatch, capsys)
    #     assert testobj.get_soorttext(waarde) == "expected_result"
    #     assert capsys.readouterr().out == ("")



class TestActie:
    """unittests for dml_trac.Actie
    """
    def setup_testobj(self, monkeypatch, capsys):
        """stub for dml_trac.Actie object

        create the object skipping the normal initialization
        intercept messages during creation
        return the object so that other methods can be monkeypatched in the caller
        """
        def mock_init(self, *args):
            "stub"
            print('called Actie.__init__ with args', args)
        monkeypatch.setattr(testee.Actie, '__init__', mock_init)
        testobj = testee.Actie()
        assert capsys.readouterr().out == 'called Actie.__init__ with args ()\n'
        return testobj

    def test_init(self, monkeypatch, capsys):
        """unittest for Actie.__init__
        """
        class MockSettings:
            def __init__(self, *args):
                print('called Settings.__init__ with args', args)
        class MockConn:
            pass
        class MockRow:
            pass
        def mock_connect(*args):
            print('called sqlite.connect with args', args)
            return MockConn()
        def mock_read(*args):
            print('called Actie.read with args', args)
        monkeypatch.setattr(testee, 'Settings', MockSettings)
        monkeypatch.setattr(testee.sql, 'connect', mock_connect)
        monkeypatch.setattr(testee.sql, 'Row', MockRow)
        monkeypatch.setattr(testee.Actie, 'read', mock_read)
        testobj = testee.Actie('naam', 'id')
        assert testobj.meld == ''
        assert testobj.naam == 'naam'
        assert isinstance(testobj.settings, testee.Settings)
        assert testobj.id == 'id'
        assert testobj.over == ''
        assert testobj.titel == ''
        assert testobj.gewijzigd == ''
        assert testobj.status == 1
        assert testobj.soort == 1
        assert not testobj.arch
        assert testobj.melding == ''
        assert not testobj.exists
        assert testobj.imagelist == []
        assert isinstance(testobj.con, MockConn)
        assert testobj.con.row_factory == MockRow
        assert capsys.readouterr().out == (
                "called Settings.__init__ with args ('naam',)\n"
                "called sqlite.connect with args ('/home/albert/lemontrac/db/trac.db',)\n"
                f"called Actie.read with args ({testobj},)\n")
        testobj = testee.Actie('naam', 'id', 'user')
        assert testobj.meld == ''
        assert testobj.naam == 'naam'
        assert isinstance(testobj.settings, testee.Settings)
        assert testobj.id == 'id'
        assert testobj.over == ''
        assert testobj.titel == ''
        assert testobj.gewijzigd == ''
        assert testobj.status == 1
        assert testobj.soort == 1
        assert not testobj.arch
        assert testobj.melding == ''
        assert not testobj.exists
        assert testobj.imagelist == []
        assert isinstance(testobj.con, MockConn)
        assert testobj.con.row_factory == MockRow
        assert capsys.readouterr().out == (
                "called Settings.__init__ with args ('naam',)\n"
                "called sqlite.connect with args ('/home/albert/lemontrac/db/trac.db',)\n"
                f"called Actie.read with args ({testobj},)\n")
        with pytest.raises(testee.DataError) as e:
            testobj = testee.Actie('naam', '0')
        assert str(e.value) == 'Illegal operation: create new action'
        with pytest.raises(testee.DataError) as e:
            testobj = testee.Actie('naam', 0)
        assert str(e.value) == 'Illegal operation: create new action'

    def test_read(self, monkeypatch, capsys):
        """unittest for Actie.read
        """
        def mock_get(*args):
            print("called getsql with args", args)
            return []
        def mock_get_2(*args):
            print("called getsql with args", args)
            if 'from ticket_change' in args[1]:
                return []
            return [(1, 'xxx', 1000000, 2000000, 'yyy', 'zzz', 'qqq', 'rrr')]
        def mock_get_3(*args):
            print("called getsql with args", args)
            if 'from ticket_change' in args[1]:
                return [(1000000, 'xxx', 'old', 'new'),
                        (2000000, 'component', '', 'new'),
                        (3000000, 'description', '', 'new'),
                        (4000000, 'type', '', 'new'),
                        (5000000, 'status', '', 'new'),
                        (6000000, 'summary', '', 'new'),
                        (7000000, 'comment', '', 'new'),
                        (8000000, 'resolution', '', 'new'),
                        (9000000, 'resolution', 'old', ''),
                        (10000000, 'component', 'old', 'new'),
                        (11000000, 'description', 'old', 'new'),
                        (12000000, 'type', 'old', 'new'),
                        (13000000, 'status', 'old', 'new'),
                        (14000000, 'summary', 'old', 'new'),
                        (15000000, 'comment', 'old', 'new'),
                        (16000000, 'resolution', 'old', 'new')]
            return [(1, 'xxx', 1000000, 2000000, 'yyy', 'zzz', 'qqq', 'rrr')]
        class MockDateTime:
            def fromtimestamp(arg):
                print(f"called datetime.datetime.fromtimestamp with arg {arg}")
                return origdatetime(1, 1, int(arg))
        monkeypatch.setattr(testee, 'getsql', mock_get)
        origdatetime = testee.dt.datetime
        monkeypatch.setattr(testee.dt, 'datetime', MockDateTime)
        testobj = self.setup_testobj(monkeypatch, capsys)
        testobj.con = 'connection'
        testobj.id = 'id'
        testobj.read()
        assert not testobj.exists
        assert capsys.readouterr().out == (
                "called getsql with args"
                " ('connection', 'select id, type, time, changetime, status, resolution,"
                " summary, description from ticket where id = ?', ('id',))\n")
        monkeypatch.setattr(testee, 'getsql', mock_get_2)
        testobj.read()
        assert testobj.exists
        assert testobj.id == '   1'
        assert testobj.soort == 'xxx'
        assert testobj.datum == '01-01-0001 00:00:00'
        assert testobj.updated == '02-01-0001 00:00:00'
        assert testobj.status == 'yyy'
        assert testobj.result == 'zzz'
        assert testobj.titel == 'qqq'
        assert testobj.melding == 'rrr'
        assert testobj.events == []
        assert capsys.readouterr().out == (
                "called getsql with args"
                " ('connection', 'select id, type, time, changetime, status, resolution,"
                " summary, description from ticket where id = ?', ('id',))\n"
                "called datetime.datetime.fromtimestamp with arg 1.0\n"
                "called datetime.datetime.fromtimestamp with arg 2.0\n"
                "called getsql with args"
                " ('connection', 'select time, field, oldvalue, newvalue"
                " from ticket_change where ticket = ?', ('   1',))\n")
        monkeypatch.setattr(testee, 'getsql', mock_get_3)
        testobj.id = 'id'
        testobj.read()
        assert testobj.exists
        assert testobj.id == '   1'
        assert testobj.soort == 'xxx'
        assert testobj.datum == '01-01-0001 00:00:00'
        assert testobj.updated == '02-01-0001 00:00:00'
        assert testobj.status == 'yyy'
        assert testobj.result == 'zzz'
        assert testobj.titel == 'qqq'
        assert testobj.melding == 'rrr'
        assert testobj.events == [
                ('02-01-0001 00:00:00', 'component (project) ingesteld op "new"'),
                ('03-01-0001 00:00:00', 'description opgegeven'),
                ('04-01-0001 00:00:00', 'type gewijzigd van "" in "new"'),
                ('05-01-0001 00:00:00', 'status gewijzigd van "" in "new"'),
                ('06-01-0001 00:00:00', 'summary opgegeven'),
                ('07-01-0001 00:00:00', 'new'),
                ('08-01-0001 00:00:00', 'oplossing ingesteld op "new"'),
                ('09-01-0001 00:00:00', 'oplossing ("old") verwijderd'),
                ('10-01-0001 00:00:00', 'component (project) gewijzigd van "old" in "new"'),
                ('11-01-0001 00:00:00', 'description gewijzigd'),
                ('12-01-0001 00:00:00', 'type gewijzigd van "old" in "new"'),
                ('13-01-0001 00:00:00', 'status gewijzigd van "old" in "new"'),
                ('14-01-0001 00:00:00', 'summary gewijzigd'),
                ('15-01-0001 00:00:00', 'new'),
                ('16-01-0001 00:00:00', 'oplossing gewijzigd van "old" in "new"')]
        assert capsys.readouterr().out == (
                "called getsql with args"
                " ('connection', 'select id, type, time, changetime, status, resolution,"
                " summary, description from ticket where id = ?', ('id',))\n"
                "called datetime.datetime.fromtimestamp with arg 1.0\n"
                "called datetime.datetime.fromtimestamp with arg 2.0\n"
                "called getsql with args"
                " ('connection', 'select time, field, oldvalue, newvalue"
                " from ticket_change where ticket = ?', ('   1',))\n"
                "called datetime.datetime.fromtimestamp with arg 1.0\n"
                "called datetime.datetime.fromtimestamp with arg 2.0\n"
                "called datetime.datetime.fromtimestamp with arg 3.0\n"
                "called datetime.datetime.fromtimestamp with arg 4.0\n"
                "called datetime.datetime.fromtimestamp with arg 5.0\n"
                "called datetime.datetime.fromtimestamp with arg 6.0\n"
                "called datetime.datetime.fromtimestamp with arg 7.0\n"
                "called datetime.datetime.fromtimestamp with arg 8.0\n"
                "called datetime.datetime.fromtimestamp with arg 9.0\n"
                "called datetime.datetime.fromtimestamp with arg 10.0\n"
                "called datetime.datetime.fromtimestamp with arg 11.0\n"
                "called datetime.datetime.fromtimestamp with arg 12.0\n"
                "called datetime.datetime.fromtimestamp with arg 13.0\n"
                "called datetime.datetime.fromtimestamp with arg 14.0\n"
                "called datetime.datetime.fromtimestamp with arg 15.0\n"
                "called datetime.datetime.fromtimestamp with arg 16.0\n")

    def test_cleanup(self, monkeypatch, capsys):
        """unittest for Actie.cleanup
        """
        # not implemented
        # testobj = self.setup_testobj(monkeypatch, capsys)
        # assert testobj.cleanup() == "expected_result"
        # assert capsys.readouterr().out == ("")
