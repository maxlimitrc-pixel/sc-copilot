"""Offline acceptance tests. Runs on the bundled index without starting the game."""
from flight_voice import Conversation,wake_text
from knowledge import install,stats
from companion import respond
install()
assert stats()['total']>50000
assert wake_text('Nova, where is Daymar?')=='where is Daymar?'
assert wake_text('ordinary conversation') is None
c=Conversation()
for q,wanted in [
 ('What is the DPS of Attrition five','875'),('Where can I buy it','Attrition-5'),
 ('source','UEX'),('repeat','Attrition-5'),
 ('compare Gladius and Arrow','Anvil Arrow'),('what is the stock quantum drive on the Polaris','Erebos'),
 ('where can I buy it','Erebos'),('where can I mine Gold in Stanton','Stanton'),
 ('where can I sell it','Gold'),('scan 17,140','Aluminium'),('value 32 SCU Gold','gross value'),
 ('Wikelo Golem','Wikelo Favor'),('Omnisky III Cannon blueprint','Hadanite'),
 ('Can my Helix one break a twelve thousand kilogram rock','resistance'),
 ('twenty five percent','16,088'),('what is the cargo capacity of a Prospector','32 SCU'),
 ('Red Wind missions','Red Wind'),('quantum travel within a system','mobiGlas'),
 ('what is the maximum speed of the F7A Hornet mk ii','1146'),('where can I buy a Helix 1','Helix I Mining Laser'),
 ('where can i buy a helix 2','Helix II Mining Laser'),('where is Daymar','Crusader'),
 ('zzztotallyunknown','No matching'),('wiki piracy','off')]:
    t=c.answer(q)
    assert wanted.lower() in t.lower(),(q,t)
    print('PASS',q)
assert '11,700' in respond({'q':'Can Helix one break a 12000 kg rock with 40 percent adjusted resistance'})['text']
assert 'name that head' in respond({'q':'which heads break 12000 kg at 25 percent adjusted resistance'})['text']
print('Offline checks passed')
