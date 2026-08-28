#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "MtlWorldStreamingSettings.h"
#include "MtlGameModeBase.generated.h"

/**
 * Server-authoritative rules for the Montreal greybox.
 * Does not exist on clients — put replicated match data on GameState later.
 */
UCLASS()
class MTLGAME_API AMtlGameModeBase : public AGameModeBase
{
	GENERATED_BODY()

public:
	AMtlGameModeBase();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;

	UFUNCTION(BlueprintPure, Category="MTL|World")
	EMtlWorldDomain GetDefaultWorldDomain() const { return DefaultWorldDomain; }

protected:
	void EnsureGreyboxArena();

	/** Maps that are RESO interiors must set this to IndoorRESOUnderground. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="MTL|World")
	EMtlWorldDomain DefaultWorldDomain = EMtlWorldDomain::Outdoor;
};
